"""Animated splash / loading screen for AlgoLens (Photoshop-style ribbon).

The app opens as a small frameless window with a see-through background,
so only the ribbon design (loading_screen.png) shows, with its own soft
edges. main.py reports each startup stage to the splash, so the bar and the
status line follow what the app is really doing. When loading is done, the
splash window becomes the normal app window.

Layout:
    left ribbon:   (logo)  AlgoLens
                           SEE THE LOGIC. VISUALIZE THE ALGORITHM.
                   Version 1.0
                   Loading Sorting...                  <- status (changes)
                   [=========-----------]  45%         <- smooth progress bar
                   (c) 2026 AlgoLens. All rights reserved.
    right panel:   | the description paragraph

The ribbon picture: the first image in the Images folder whose name has
"loading" or "splash" in it (BG_FILE first). If there is none, a rounded
maroon gradient card is drawn instead, so the splash never looks broken.

How it works:
  * Splash(page, logo)           builds the banner over the design
  * splash.show()                puts it on the page (nothing visible yet)
  * await splash.play_intro()    the opening: logo, ribbon, texts (call once
                                 the window is really on screen)
    (splash.start() shows everything at once instead, with no opening)
  * await splash.step(0.4, "Loading...")   moves the bar, changes the text
  * await splash.finish(handoff) fills the bar, waits out the minimum time,
                                 then calls handoff() so main.py can swap in
                                 the full window

SPLASH_W / SPLASH_H / SPLASH_SHAPE are used by main.py too. SPLASH_SHAPE is
only used by the older "cut the window to a shape" mode (see main.py).
"""

import asyncio
import os
import time

import flet as ft

from about_page import APP_NAME, APP_VERSION

# ---- the splash window (logical pixels). The design is 1536 x 861.
BG_FILE = "loading_screen.png"
IMAGES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Images")
SPLASH_W = 960
SPLASH_H = 538       # 1536 x 861 scaled to 960 wide
# Outline of the design, as fractions of its width and height.
SPLASH_SHAPE = [
    (0.0, 0.0952), (0.3477, 0.2973), (0.3848, 0.2706), (0.6016, 0.1591),
    (0.6185, 0.1545), (0.627, 0.1742), (0.8802, 0.0221), (0.9993, 0.0232),
    (0.9993, 0.8235), (0.6602, 1.0), (0.61, 1.0), (0.0, 0.8746),
]

# ---- timing
MIN_SHOW_SECONDS = 3.6   # the splash stays at least this long (intro included)
INTRO_MS = 800           # the texts fade and slide in
# The opening (see play_intro): the logo pops in alone, the ribbon unfolds
# from the fold line while the logo glides to its place, then the texts.
LOGO_POP_MS = 520        # the logo appears in the middle
LOGO_HOLD = 0.35         # seconds it stays there alone
UNFOLD_MS = 760          # each half of the ribbon opening
RIGHT_DELAY = 0.14       # the right half starts a moment after the left
LOGO_MOVE_MS = 820       # the logo gliding to its place
LOGO_START_SCALE = 1.35  # how big the logo is while alone in the middle
FOLD_X = 595             # where the ribbon folds (window pixels)
BAR_MS = 380             # the bar glides to each new value
STEP_PAUSE = 0.2         # a rest after each stage so the bar visibly climbs
PULSE = True             # the logo breathes gently while loading

# ---- look
CREAM = "#F3E7CF"        # "Algo"
GOLD = "#E3C066"         # "Lens"
WHITE = "#FFFFFF"
SOFT = "#EBD9D6"         # the smaller texts
PLATE = "#F6EFE4"        # the round plate behind the logo
FONT = "Arial"
FALLBACK_GRADIENT = ["#5D0317", "#7A0C22", "#C71F35"]   # no picture found

TAGLINE = "SEE THE LOGIC. VISUALIZE THE ALGORITHM."
COPYRIGHT = f"© 2026 {APP_NAME}. All rights reserved."
DESCRIPTION = (
    f"{APP_NAME} is an interactive learning platform designed to make data "
    "structures and algorithms easier to understand. Through step-by-step "
    "visualizations, it transforms complex operations into clear and "
    "meaningful representations. Explore sorting algorithms, searching "
    "techniques, linked lists, stacks, queues, trees, and graphs while "
    "observing how data moves, changes, and interacts. Built to support "
    f"learning through visualization, {APP_NAME} bridges the gap between "
    "theoretical concepts and practical understanding, helping students "
    "develop stronger problem-solving skills and a deeper appreciation of "
    "algorithmic thinking."
)

# ---- positions in the window (x from the left, y from the top)
LEFT = 40                # the left column
BRAND_Y = 168            # logo + name
PLATE_SIZE = 96
LOGO_SIZE = 80
NAME_SIZE = 46
VERSION_Y = 290
STATUS_Y = 316
BAR_W, BAR_H = 300, 7
COPYRIGHT_Y = 432
DESC_X, DESC_Y, DESC_W = 636, 101, 300   # the right panel paragraph
DESC_SIZE = 10.5


def find_background():
  """The ribbon picture's file name (inside Images), or None."""
  try:
    names = sorted(os.listdir(IMAGES))
  except OSError:
    return None
  if BG_FILE in names:
    return BG_FILE
  for name in names:
    low = name.lower()
    if (("loading" in low or "splash" in low)
        and low.endswith((".png", ".webp"))):
      return name
  return None


def _fill_fit():
  fit = getattr(ft, "BoxFit", None) or getattr(ft, "ImageFit", None)
  return getattr(fit, "FILL", None) if fit else None


class Splash:

  def __init__(self, page, logo=None):
    self.page = page
    self.t0 = time.time()
    self.alive = True
    self.shown = 0.0   # the bar never moves backwards
    slide = ft.Animation(INTRO_MS, ft.AnimationCurve.EASE_OUT_CUBIC)
    fade = ft.Animation(INTRO_MS, ft.AnimationCurve.EASE_OUT)
    unfold = ft.Animation(UNFOLD_MS, ft.AnimationCurve.EASE_OUT_CUBIC)

    # ---- the ribbon, as two halves that open from the fold line
    self.background_file = find_background()

    def half(left_side):
      """One half of the ribbon picture, revealed outward from the fold.
      A clipping box starts with no width at the fold line and widens; the
      picture inside never moves or stretches, it is just uncovered."""
      width = FOLD_X if left_side else SPLASH_W - FOLD_X
      picture = ft.Container(
          content=ft.Stack(
              [ft.Image(src=self.background_file,
                        left=0 if left_side else -FOLD_X, top=0,
                        width=SPLASH_W, height=SPLASH_H, fit=_fill_fit())],
              width=width, height=SPLASH_H),
          width=width, height=SPLASH_H,
      )
      box = ft.Container(
          content=picture,
          left=FOLD_X, top=0, width=0, height=SPLASH_H,
          # the left half is pinned to its right edge (the fold), so it
          # grows leftward; the right half grows rightward
          alignment=ft.Alignment(1 if left_side else -1, 0),
          clip_behavior=ft.ClipBehavior.HARD_EDGE,
          opacity=0,
          animate=unfold, animate_position=unfold, animate_opacity=unfold,
      )
      box.data = {"left": 0 if left_side else FOLD_X, "width": width}
      return box

    if self.background_file:
      self.halves = [half(True), half(False)]
    else:
      print(f"[splash] No ribbon picture in {IMAGES} (looked for {BG_FILE} "
            "or a file with 'loading' / 'splash' in its name). Drawing a "
            "plain card instead.")
      card = ft.Container(
          left=0, top=0, width=SPLASH_W, height=SPLASH_H, border_radius=22,
          gradient=ft.LinearGradient(begin=ft.Alignment(-1, 0),
                                     end=ft.Alignment(1, 0),
                                     colors=FALLBACK_GRADIENT),
          opacity=0, animate_opacity=unfold,
      )
      card.data = None
      self.halves = [card]

    # ---- the logo on its cream plate. It starts alone in the middle and
    # glides to its place on the left once the ribbon opens.
    if logo:
      picture = ft.Image(src=logo, width=LOGO_SIZE, height=LOGO_SIZE)
    else:
      picture = ft.Icon(ft.Icons.SEARCH_ROUNDED, color="#801414",
                        size=LOGO_SIZE * 0.6)
    self.plate = ft.Container(
        content=picture,
        width=PLATE_SIZE, height=PLATE_SIZE,
        border_radius=PLATE_SIZE / 2,
        alignment=ft.Alignment(0, 0),
        bgcolor=PLATE,
        shadow=[ft.BoxShadow(blur_radius=22, spread_radius=0,
                             color="#66000000", offset=ft.Offset(0, 8))],
        left=(SPLASH_W - PLATE_SIZE) / 2, top=(SPLASH_H - PLATE_SIZE) / 2,
        scale=0.6, opacity=0,
        animate_scale=ft.Animation(LOGO_POP_MS,
                                   ft.AnimationCurve.EASE_OUT_BACK),
        animate_opacity=ft.Animation(LOGO_POP_MS, ft.AnimationCurve.EASE_OUT),
        animate_position=ft.Animation(LOGO_MOVE_MS,
                                      ft.AnimationCurve.EASE_IN_OUT_CUBIC),
    )

    # ---- the name and tagline, to the right of the logo's final place
    letters = dict(size=NAME_SIZE, weight=ft.FontWeight.BOLD,
                   font_family=FONT, no_wrap=True)
    name = ft.Row([ft.Text("Algo", color=CREAM, **letters),
                   ft.Text("Lens", color=GOLD, **letters)],
                  spacing=0, tight=True)
    tagline = ft.Text(TAGLINE, size=11.5, weight=ft.FontWeight.BOLD,
                      color=WHITE, font_family=FONT, no_wrap=True,
                      style=ft.TextStyle(letter_spacing=0.6))
    self.brand = ft.Container(
        content=ft.Column([name, tagline], spacing=2, tight=True),
        left=LEFT + PLATE_SIZE + 18, top=BRAND_Y, height=PLATE_SIZE,
        alignment=ft.Alignment(-1, 0),
        opacity=0, offset=ft.Offset(-0.06, 0),
        animate_opacity=slide, animate_offset=slide,
    )

    # ---- version, status and the progress bar (see-through track)
    self.status = ft.Text(f"Initializing {APP_NAME}...", size=11.5,
                          color=SOFT, no_wrap=True, font_family=FONT)
    self.percent = ft.Text("0%", size=11, weight=ft.FontWeight.BOLD,
                           color=WHITE, font_family=FONT)
    self.fill = ft.Container(
        width=0, height=BAR_H, border_radius=BAR_H / 2,
        bgcolor=CREAM,
        animate=ft.Animation(BAR_MS, ft.AnimationCurve.EASE_OUT_CUBIC),
    )
    track = ft.Container(
        content=self.fill,
        width=BAR_W, height=BAR_H,
        border_radius=BAR_H / 2,
        alignment=ft.Alignment(-1, 0),
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        bgcolor="#33FFFFFF",
    )
    self.loader = ft.Container(
        content=ft.Column(
            [ft.Text(f"Version {APP_VERSION}", size=11.5,
                     weight=ft.FontWeight.BOLD, color=WHITE,
                     font_family=FONT),
             ft.Container(height=6),
             self.status,
             ft.Container(height=4),
             ft.Row([track, self.percent], spacing=10, tight=True,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER)],
            spacing=0, tight=True,
        ),
        left=LEFT, top=VERSION_Y,
        opacity=0, animate_opacity=fade,
    )
    self.copyright = ft.Container(
        content=ft.Text(COPYRIGHT, size=10.5, color=SOFT, font_family=FONT),
        left=LEFT, top=COPYRIGHT_Y,
        opacity=0, animate_opacity=fade,
    )

    # ---- right panel: the description, beside the design's red line
    self.about = ft.Container(
        content=ft.Text(DESCRIPTION, size=DESC_SIZE, color=WHITE,
                        font_family=FONT, text_align=ft.TextAlign.JUSTIFY),
        left=DESC_X, top=DESC_Y, width=DESC_W,
        opacity=0, offset=ft.Offset(0.04, 0),
        animate_opacity=slide, animate_offset=slide,
    )

    # The banner is a fixed size and fills the (see-through) window. The
    # logo is last, so it stays on top of the ribbon while it glides.
    # An almost invisible layer (alpha 1 of 255) that always fills the
    # window: a see-through window whose first frames are empty can be
    # sized wrongly by Windows and then drawn stretched.
    anchor = ft.Container(left=0, top=0, width=SPLASH_W, height=SPLASH_H,
                          bgcolor="#01000000")
    banner = ft.Container(
        content=ft.Stack(
            [anchor] + self.halves + [self.brand, self.loader, self.copyright,
                           self.about, self.plate],
            width=SPLASH_W, height=SPLASH_H),
        width=SPLASH_W, height=SPLASH_H,
    )
    self.view = ft.Container(
        content=banner,
        left=0, top=0, right=0, bottom=0,
        alignment=ft.Alignment(0, 0),
        bgcolor=ft.Colors.TRANSPARENT,   # outside the ribbon: see-through
        opacity=1,
        animate_opacity=ft.Animation(450, ft.AnimationCurve.EASE_IN),
    )

  # ------------------------------------------------------------- helpers
  def _refresh(self):
    try:
      self.page.update()
    except Exception:
      pass  # a splash problem must never stop the app from starting

  async def _breathe(self):
    grow = True
    while self.alive:
      self.plate.scale = 1.04 if grow else 1.0
      self._refresh()
      grow = not grow
      await asyncio.sleep(INTRO_MS / 1000)

  def _fix_window_size(self):
    """Set the window to the splash size again, so Windows lays it out
    (and draws it) at exactly that size."""
    try:
      window = self.page.window
      window.width = SPLASH_W + 1
      self._refresh()
      window.width = SPLASH_W
      window.height = SPLASH_H
      self._refresh()
    except Exception:
      pass

  def _open(self, piece):
    if piece.data:   # a ribbon half: widen it out from the fold
      piece.left = piece.data["left"]
      piece.width = piece.data["width"]
    piece.opacity = 1

  def _logo_home(self):
    self.plate.left = LEFT
    self.plate.top = BRAND_Y
    self.plate.scale = 1

  def _show_texts(self):
    self.brand.opacity = 1
    self.brand.offset = ft.Offset(0, 0)

  def _show_details(self):
    for part in (self.loader, self.copyright, self.about):
      part.opacity = 1
    self.about.offset = ft.Offset(0, 0)

  def _start_breathing(self):
    if PULSE:
      try:
        self.page.run_task(self._breathe)
      except Exception:
        pass

  # ----------------------------------------------------------------- API
  def show(self):
    """Put the (still invisible) splash on the page."""
    self.page.overlay.append(self.view)
    self._refresh()

  async def play_intro(self):
    """The opening. Call it once the window is really on screen; loading
    continues after it (about 2.5 seconds)."""
    self.t0 = time.time()
    self._fix_window_size()
    # 1) the logo pops in, alone in the middle
    self.plate.opacity = 1
    self.plate.scale = LOGO_START_SCALE
    self._refresh()
    await asyncio.sleep(LOGO_POP_MS / 1000 + LOGO_HOLD)
    # 2) the ribbon unfolds from the fold line while the logo glides home
    self._open(self.halves[0])
    self._logo_home()
    self._refresh()
    if len(self.halves) > 1:
      await asyncio.sleep(RIGHT_DELAY)
      self._open(self.halves[1])
      self._refresh()
    await asyncio.sleep(max(UNFOLD_MS, LOGO_MOVE_MS) / 1000 * 0.75)
    # 3) the name slides in beside the logo, then everything else
    self._show_texts()
    self._refresh()
    await asyncio.sleep(0.25)
    self._show_details()
    self._refresh()
    await asyncio.sleep(INTRO_MS / 1000 * 0.6)
    self._start_breathing()

  def start(self):
    """Show everything at once (no opening)."""
    self.t0 = time.time()
    for piece in self.halves:
      self._open(piece)
    self.plate.opacity = 1
    self._logo_home()
    self._show_texts()
    self._show_details()
    self._refresh()
    self._start_breathing()

  def progress(self, fraction, text=None):
    """Move the bar to `fraction` (0 to 1) and show `text` above it."""
    self.shown = max(self.shown, min(1.0, fraction))
    self.fill.width = BAR_W * self.shown
    self.percent.value = f"{round(self.shown * 100)}%"
    if text is not None:
      self.status.value = text
    self._refresh()

  async def step(self, fraction, text=None):
    """progress(), then a short rest. The rest matters: while the app builds
    its pages it can't draw, so this gives the window time to show the new
    bar position before the next heavy stage starts."""
    self.progress(fraction, text)
    await asyncio.sleep(STEP_PAUSE)

  def remove(self):
    """Take the splash off the page."""
    self.alive = False
    try:
      self.page.overlay.remove(self.view)
    except ValueError:
      pass
    self._refresh()

  async def finish(self, handoff=None):
    """Fill the bar and wait out the minimum time. Then handoff() (async) is
    called to turn the splash window into the app window; without one, the
    splash just fades away."""
    self.progress(1.0, "Ready")
    await asyncio.sleep(max(0.0, MIN_SHOW_SECONDS - (time.time() - self.t0))
                        + BAR_MS / 1000 + 0.15)
    self.alive = False
    self.plate.scale = 1
    if handoff is not None:
      await handoff()
      return
    self.view.opacity = 0
    self._refresh()
    await asyncio.sleep(0.5)
    self.remove()
