"""Animated splash / loading screen for AlgoLens (Photoshop-style ribbon).

The app opens as a small frameless window with a see-through background,
so only the ribbon design (loading_screen.png) shows, with its own soft
edges. main.py reports each startup stage to the splash, so the bar, the
status line and the topic chips follow what the app is really doing. When
loading is done, the splash window becomes the normal app window.

Layout:
    left ribbon:   (logo)  AlgoLens  [v1.0]
                           SEE THE LOGIC. VISUALIZE THE ALGORITHM.
                   Loading Sorting...                          45%
                   [==========~~~~~·-----------------]   <- glowing bar
                   ( ) ( ) (*) ( ) ( ) ( ) ( )             <- the 7 topics
                   Tip: press Space to play / pause
                   (c) 2026 The AlgoLens Team · MIT License
    right panel:   one line about the app, three features, and a small
                   bubble sort that runs while the app loads

The opening (play_intro): the logo spins in alone in the middle, the
ribbon unfolds from its fold line while the logo glides to its place, the
name types in letter by letter, then everything else slides in. While
loading, a ripple ring pulses out of the logo, a shimmer sweeps the bar,
the percent counts up smoothly and each status message slides in.

The ribbon picture: the first image in the Images folder whose name has
"loading" or "splash" in it (BG_FILE first). If there is none, a rounded
maroon gradient card is drawn instead, so the splash never looks broken.

How it works:
  * Splash(page, logo, topics)   builds the banner over the design
                                 (topics: [(name, icon)] for the chips)
  * splash.show()                puts it on the page (nothing visible yet)
  * await splash.play_intro()    the opening (call once the window is on
                                 screen)
  * await splash.step(0.4, "Loading Sorting...")   moves the bar, changes
                                 the text; "Loading <topic>..." also
                                 lights that topic's chip
  * await splash.finish(handoff) fills the bar, waits out the minimum time,
                                 then calls handoff() so main.py can swap in
                                 the full window

SPLASH_W / SPLASH_H / SPLASH_SHAPE are used by main.py too (and FONT,
CREAM, GOLD for the sidebar's "AlgoLens"). SPLASH_SHAPE is only used by the
older "cut the window to a shape" mode (see main.py).
"""

import asyncio
import os
import random
import time

import flet as ft

import palette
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
MIN_SHOW_SECONDS = 4.2   # the splash stays at least this long (intro included)
INTRO_MS = 700           # texts fade and slide in
LOGO_POP_MS = 620        # the logo spins in, in the middle
LOGO_HOLD = 0.3          # seconds it stays there alone
UNFOLD_MS = 760          # each half of the ribbon opening
RIGHT_DELAY = 0.14       # the right half starts a moment after the left
LOGO_MOVE_MS = 820       # the logo gliding to its place
LOGO_START_SCALE = 1.35  # how big the logo is while alone in the middle
LETTER_GAP = 0.045       # seconds between the name's letters appearing
FOLD_X = 595             # where the ribbon folds (window pixels)
BAR_MS = 420             # the bar glides to each new value
STEP_PAUSE = 0.2         # a rest after each stage so the bar visibly climbs
RIPPLE_MS = 1500         # one ripple ring pulsing out of the logo
SHIMMER_MS = 1100        # the light sweeping along the bar
SORT_MS = 260            # one swap of the little bubble sort

# ---- look
CREAM = "#F3E7CF"        # "Algo"
GOLD = "#E3C066"         # "Lens"
WHITE = "#FFFFFF"
SOFT = "#EBD9D6"         # the smaller texts
DIM = "#B8EBD9D6"        # SOFT at 72%: the quietest texts
PLATE = "#F6EFE4"        # the round plate behind the logo
GLASS = "#1FFFFFFF"      # 12% white: chips and the bar's track
GLASS_EDGE = "#33FFFFFF"
INK = palette.MAROON_FIXED
FONT = "Arial"
BODY_FONT = "Segoe UI"   # Windows' interface font (others fall back)
FALLBACK_GRADIENT = ["#5D0317", "#7A0C22", "#C71F35"]   # no picture found

TAGLINE = "SEE THE LOGIC. VISUALIZE THE ALGORITHM."
# Matches LICENSE (MIT, "The AlgoLens Team").
COPYRIGHT = f"© 2026 The {APP_NAME} Team · Released under the MIT License"
INTRO_LINE = ("An interactive way to learn data structures and algorithms: "
              "watch each step happen while the matching code lights up.")
FEATURES = [
    ("PLAY_CIRCLE_OUTLINE_ROUNDED", "Watch every step",
     "Arrays, sorting, linked lists, stacks, queues, trees and graphs."),
    ("CODE_ROUNDED", "Read the code live",
     "Each step lights up its line in Pseudocode, C, C++, Java or Python."),
    ("TUNE_ROUNDED", "Learn at your pace",
     "Step forward or back, change the speed, try your own data."),
]
TIPS = [
    "Press Space to play or pause any animation.",
    "Press → for one step, ← to go back a step.",
    "Press ? anytime to see every shortcut.",
    "Press Play on Arrays, Linked List or Trees for a traversal.",
    "Ctrl + and Ctrl - zoom the code panel.",
    "Dark mode is one click away, in the sidebar.",
]

# ---- positions in the window (x from the left, y from the top)
LEFT = 40                # the left column
BRAND_Y = 158            # logo + name
PLATE_SIZE = 96
LOGO_SIZE = 80
NAME_SIZE = 46
STATUS_Y = 280
BAR_W, BAR_H = 330, 8
CHIP = 34                # a topic chip
TIP_Y = 398
COPYRIGHT_Y = 438
PANEL_X, PANEL_Y, PANEL_W = 638, 92, 292   # the right panel
SORT_BARS = 9
SORT_W, SORT_H = 250, 50   # the little bubble sort (kept inside the ribbon)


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


def _icon(name, fallback="CIRCLE"):
  return getattr(ft.Icons, name, getattr(ft.Icons, fallback))


class Splash:

  def __init__(self, page, logo=None, topics=None):
    self.page = page
    self.t0 = time.time()
    self.alive = True
    self.shown = 0.0     # the bar never moves backwards
    self.counted = 0.0   # what the percent shows (it counts up to shown)
    self.topic_names = [name for name, _icon_ in (topics or [])]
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

    # ---- the logo on its cream plate, and the ripple ring behind it
    if logo:
      picture = ft.Image(src=logo, width=LOGO_SIZE, height=LOGO_SIZE)
    else:
      picture = ft.Icon(ft.Icons.SEARCH_ROUNDED, color=palette.MAROON,
                        size=LOGO_SIZE * 0.6)
    self.plate = ft.Container(
        content=picture,
        width=PLATE_SIZE, height=PLATE_SIZE,
        border_radius=PLATE_SIZE / 2,
        alignment=ft.Alignment(0, 0),
        bgcolor=PLATE,
        shadow=[ft.BoxShadow(blur_radius=26, spread_radius=0,
                             color="#70000000", offset=ft.Offset(0, 10))],
        left=(SPLASH_W - PLATE_SIZE) / 2, top=(SPLASH_H - PLATE_SIZE) / 2,
        scale=0.4, opacity=0, rotate=ft.Rotate(-1.2),
        animate_scale=ft.Animation(LOGO_POP_MS,
                                   ft.AnimationCurve.EASE_OUT_BACK),
        animate_opacity=ft.Animation(LOGO_POP_MS, ft.AnimationCurve.EASE_OUT),
        animate_rotation=ft.Animation(LOGO_POP_MS + 200,
                                      ft.AnimationCurve.EASE_OUT_BACK),
        animate_position=ft.Animation(LOGO_MOVE_MS,
                                      ft.AnimationCurve.EASE_IN_OUT_CUBIC),
    )
    self.ripple = ft.Container(
        width=PLATE_SIZE, height=PLATE_SIZE, border_radius=PLATE_SIZE / 2,
        border=ft.Border.all(2, GOLD), left=LEFT, top=BRAND_Y,
        opacity=0, scale=1)

    # ---- the name (one letter at a time), the version and the tagline
    letters = dict(size=NAME_SIZE, weight=ft.FontWeight.BOLD,
                   font_family=FONT, no_wrap=True)
    self.letters = []
    for i, ch in enumerate(APP_NAME):
      letter = ft.Container(
          content=ft.Text(ch, color=CREAM if i < 4 else GOLD, **letters),
          opacity=0, offset=ft.Offset(0, 0.35),
          animate_opacity=ft.Animation(320, ft.AnimationCurve.EASE_OUT),
          animate_offset=ft.Animation(420, ft.AnimationCurve.EASE_OUT_BACK))
      self.letters.append(letter)
    # The version: small, plain and gold, on the name's baseline at its
    # lower right (like a product wordmark).
    self.version = ft.Container(
        content=ft.Text(f"v{APP_VERSION}", size=13, weight=ft.FontWeight.BOLD,
                        color=GOLD, font_family=FONT,
                        style=ft.TextStyle(letter_spacing=0.5)),
        padding=ft.Padding.only(left=6, bottom=9),
        opacity=0, offset=ft.Offset(-0.3, 0),
        animate_opacity=fade,
        animate_offset=ft.Animation(420, ft.AnimationCurve.EASE_OUT_CUBIC))
    self.tagline = ft.Container(
        content=ft.Text(TAGLINE, size=11.5, weight=ft.FontWeight.BOLD,
                        color=WHITE, font_family=FONT, no_wrap=True,
                        style=ft.TextStyle(letter_spacing=0.8)),
        opacity=0, offset=ft.Offset(0, 0.5),
        animate_opacity=slide, animate_offset=slide)
    self.brand = ft.Container(
        content=ft.Column(
            [ft.Row(self.letters + [self.version],
                    spacing=0, tight=True,
                    vertical_alignment=ft.CrossAxisAlignment.END),
             self.tagline],
            spacing=2, tight=True),
        left=LEFT + PLATE_SIZE + 18, top=BRAND_Y, height=PLATE_SIZE,
        alignment=ft.Alignment(-1, 0),
    )

    # ---- status, percent and the glowing bar
    self.status = ft.AnimatedSwitcher(
        content=self._status_text(f"Initializing {APP_NAME}..."),
        transition=ft.AnimatedSwitcherTransition.FADE,
        duration=260, reverse_duration=160,
        switch_in_curve=ft.AnimationCurve.EASE_OUT,
        switch_out_curve=ft.AnimationCurve.EASE_IN)
    self.percent = ft.Text("0%", size=12, weight=ft.FontWeight.BOLD,
                           color=GOLD, font_family=FONT)
    self.shimmer = ft.Container(
        width=70, height=BAR_H, left=-70, top=0,
        gradient=ft.LinearGradient(
            begin=ft.Alignment(-1, 0), end=ft.Alignment(1, 0),
            colors=["#00FFFFFF", "#B3FFFFFF", "#00FFFFFF"]))
    self.fill = ft.Container(
        content=ft.Stack([self.shimmer], width=BAR_W, height=BAR_H),
        width=0, height=BAR_H, border_radius=BAR_H / 2,
        gradient=ft.LinearGradient(begin=ft.Alignment(-1, 0),
                                   end=ft.Alignment(1, 0),
                                   colors=[CREAM, GOLD]),
        shadow=[ft.BoxShadow(blur_radius=12, spread_radius=0,
                             color="#99E3C066", offset=ft.Offset(0, 0))],
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        animate=ft.Animation(BAR_MS, ft.AnimationCurve.EASE_OUT_CUBIC),
    )
    track = ft.Container(
        content=self.fill, width=BAR_W, height=BAR_H,
        border_radius=BAR_H / 2, alignment=ft.Alignment(-1, 0),
        bgcolor=GLASS, border=ft.Border.all(1, GLASS_EDGE))

    # ---- the topic chips: each lights up while its page is built
    self.chips = {}
    chip_row = []
    for name, icon in (topics or []):
      chip = ft.Container(
          content=ft.Icon(icon, size=16, color=SOFT),
          width=CHIP, height=CHIP, border_radius=CHIP / 2,
          alignment=ft.Alignment(0, 0), bgcolor=GLASS,
          border=ft.Border.all(1, GLASS_EDGE), opacity=0.55,
          tooltip=name, scale=1,
          animate=ft.Animation(300, ft.AnimationCurve.EASE_OUT),
          animate_opacity=ft.Animation(300, ft.AnimationCurve.EASE_OUT),
          animate_scale=ft.Animation(300, ft.AnimationCurve.EASE_OUT_BACK))
      self.chips[name] = chip
      chip_row.append(chip)
    self.chip_label = ft.Text("", size=11, color=DIM, font_family=BODY_FONT)
    self.loader = ft.Container(
        content=ft.Column(
            [ft.Row([ft.Container(content=self.status, width=BAR_W - 40),
                     ft.Container(content=self.percent, width=40,
                                  alignment=ft.Alignment(1, 0))],
                    spacing=0, tight=True),
             ft.Container(height=8),
             track,
             ft.Container(height=16),
             ft.Row(chip_row, spacing=8, tight=True)],
            spacing=0, tight=True),
        left=LEFT, top=STATUS_Y,
        opacity=0, offset=ft.Offset(0, 0.08),
        animate_opacity=fade, animate_offset=slide)
    self.tip = ft.Container(
        content=ft.Row(
            [ft.Icon(_icon("LIGHTBULB_OUTLINE_ROUNDED", "LIGHTBULB"), size=14,
                     color=GOLD),
             ft.Text(random.choice(TIPS), size=11.5, color=SOFT,
                     font_family=BODY_FONT, italic=True)],
            spacing=6, tight=True),
        left=LEFT, top=TIP_Y, opacity=0, animate_opacity=fade)
    self.copyright = ft.Container(
        content=ft.Text(COPYRIGHT, size=10.5, color=DIM, font_family=FONT),
        left=LEFT, top=COPYRIGHT_Y, opacity=0, animate_opacity=fade)

    # ---- right panel: one line, three features, a little bubble sort
    def feature(icon, title, text):
      row = ft.Container(
          content=ft.Row(
              [ft.Container(
                  content=ft.Icon(_icon(icon), size=17, color=INK),
                  width=32, height=32, border_radius=16, bgcolor=CREAM,
                  alignment=ft.Alignment(0, 0)),
               ft.Column(
                   [ft.Text(title, size=13, weight=ft.FontWeight.BOLD,
                            color=WHITE, font_family=BODY_FONT),
                    ft.Text(text, size=11.5, color=SOFT,
                            font_family=BODY_FONT,
                            style=ft.TextStyle(height=1.3))],
                   spacing=1, tight=True, expand=True)],
              spacing=12, vertical_alignment=ft.CrossAxisAlignment.START),
          opacity=0, offset=ft.Offset(0.12, 0),
          animate_opacity=slide, animate_offset=slide)
      return row

    heading = ft.Text("INSIDE ALGOLENS", size=11, weight=ft.FontWeight.BOLD,
                      color=GOLD, font_family=FONT,
                      style=ft.TextStyle(letter_spacing=1.6))
    intro = ft.Text(INTRO_LINE, size=12.5, color="#F4E8E2",
                    font_family=BODY_FONT, weight=ft.FontWeight.W_500,
                    style=ft.TextStyle(height=1.4))
    self.features = [feature(*f) for f in FEATURES]
    self.sorter = self._build_sorter()
    self.panel_parts = [ft.Container(content=heading, opacity=0,
                                     animate_opacity=fade),
                        ft.Container(content=intro, opacity=0,
                                     offset=ft.Offset(0.08, 0),
                                     animate_opacity=slide,
                                     animate_offset=slide)]
    self.panel_parts += self.features
    self.panel_parts.append(ft.Container(content=self.sorter, opacity=0,
                                         animate_opacity=fade))
    self.panel = ft.Container(
        content=ft.Column(self.panel_parts[:2] + [ft.Container(height=4)]
                          + self.panel_parts[2:5] + [ft.Container(height=2)]
                          + self.panel_parts[5:], spacing=10, tight=True),
        left=PANEL_X, top=PANEL_Y, width=PANEL_W)

    # The banner is a fixed size and fills the (see-through) window. The
    # logo is last, so it stays on top of the ribbon while it glides.
    # An almost invisible layer (alpha 1 of 255) that always fills the
    # window: a see-through window whose first frames are empty can be
    # sized wrongly by Windows and then drawn stretched.
    anchor = ft.Container(left=0, top=0, width=SPLASH_W, height=SPLASH_H,
                          bgcolor="#01000000")
    banner = ft.Container(
        content=ft.Stack(
            [anchor] + self.halves
            + [self.ripple, self.brand, self.loader, self.tip,
               self.copyright, self.panel, self.plate],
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

  # ------------------------------------------------------------ building
  def _status_text(self, text):
    """One status message, left-aligned in its box (the switcher fades the
    old one out while this one fades in, in the same place)."""
    return ft.Container(
        content=ft.Text(text, size=12, color=SOFT, no_wrap=True,
                        font_family=BODY_FONT),
        width=BAR_W - 40, alignment=ft.Alignment(-1, 0),
        key=f"{time.time()}{text}")

  def _build_sorter(self):
    """A row of bars that bubble-sorts itself over and over (see _sort)."""
    self.sort_values = random.sample(range(2, 11), SORT_BARS)
    gap = 6
    self.bar_w = (SORT_W - gap * (SORT_BARS - 1)) / SORT_BARS
    self.bar_step = self.bar_w + gap
    self.bars = []
    for i, v in enumerate(self.sort_values):
      bar = ft.Container(
          width=self.bar_w, height=SORT_H * v / 10, left=i * self.bar_step,
          bottom=0, border_radius=ft.BorderRadius.only(top_left=4,
                                                       top_right=4),
          bgcolor="#59F3E7CF",
          animate_position=ft.Animation(SORT_MS,
                                        ft.AnimationCurve.EASE_IN_OUT),
          animate=ft.Animation(SORT_MS, ft.AnimationCurve.EASE_OUT))
      self.bars.append(bar)
    caption = ft.Text("A live bubble sort, while the app loads",
                      size=10.5, italic=True, color=DIM,
                      font_family=BODY_FONT)
    return ft.Column([ft.Stack(self.bars, width=SORT_W, height=SORT_H),
                      caption], spacing=6, tight=True)

  # ------------------------------------------------------------- helpers
  def _refresh(self):
    try:
      self.page.update()
    except Exception:
      pass  # a splash problem must never stop the app from starting

  def _update(self, *controls):
    """Redraw only these controls (cheaper than the whole page)."""
    for control in controls:
      try:
        control.update()
      except Exception:
        pass

  def _spawn(self, coro):
    try:
      self.page.run_task(coro)
    except Exception:
      pass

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

  # -------------------------------------------------- the running effects
  async def _ripple(self):
    """A gold ring pulses out of the logo, again and again."""
    ring = self.ripple
    while self.alive:
      ring.animate_scale = None
      ring.animate_opacity = None
      ring.scale, ring.opacity = 1, 0.7
      self._update(ring)
      await asyncio.sleep(0.03)
      ring.animate_scale = ft.Animation(RIPPLE_MS, ft.AnimationCurve.EASE_OUT)
      ring.animate_opacity = ft.Animation(RIPPLE_MS,
                                          ft.AnimationCurve.EASE_OUT)
      ring.scale, ring.opacity = 1.75, 0
      self._update(ring)
      await asyncio.sleep(RIPPLE_MS / 1000 + 0.2)

  async def _sweep(self):
    """A soft light sweeps along the filled part of the bar."""
    light = self.shimmer
    while self.alive:
      light.animate_position = None
      light.left = -70
      self._update(light)
      await asyncio.sleep(0.03)
      light.animate_position = ft.Animation(SHIMMER_MS,
                                            ft.AnimationCurve.EASE_IN_OUT)
      light.left = BAR_W
      self._update(light)
      await asyncio.sleep(SHIMMER_MS / 1000 + 0.35)

  async def _count(self):
    """The percent counts up to the bar's value instead of jumping."""
    while self.alive or self.counted < self.shown:
      if self.counted < self.shown:
        self.counted = min(self.shown, self.counted + max(
            0.01, (self.shown - self.counted) * 0.25))
        self.percent.value = f"{round(self.counted * 100)}%"
        self._update(self.percent)
      await asyncio.sleep(0.04)

  async def _sort(self):
    """Bubble sort the little bars: compare (gold), swap (they glide), and
    once sorted, shuffle and start again."""
    while self.alive:
      values, n = self.sort_values, len(self.sort_values)
      for end in range(n - 1, 0, -1):
        for j in range(end):
          if not self.alive:
            return
          a, b = self.bars[j], self.bars[j + 1]
          a.bgcolor = b.bgcolor = GOLD
          self._update(a, b)
          await asyncio.sleep(SORT_MS / 1000 * 0.6)
          if values[j] > values[j + 1]:
            values[j], values[j + 1] = values[j + 1], values[j]
            self.bars[j], self.bars[j + 1] = b, a
            a.left, b.left = (j + 1) * self.bar_step, j * self.bar_step
            self._update(a, b)
            await asyncio.sleep(SORT_MS / 1000)
          a.bgcolor = b.bgcolor = "#59F3E7CF"
          self._update(a, b)
        self.bars[end].bgcolor = CREAM     # this one is in its place
        self._update(self.bars[end])
      self.bars[0].bgcolor = CREAM
      self._update(self.bars[0])
      await asyncio.sleep(0.9)
      random.shuffle(values)
      for bar, v in zip(self.bars, values):
        bar.height = SORT_H * v / 10
        bar.bgcolor = "#59F3E7CF"
      self._update(*self.bars)
      await asyncio.sleep(SORT_MS / 1000 + 0.2)

  def _light_topic(self, text):
    """"Loading Sorting..." lights the Sorting chip; earlier ones are done."""
    if not text or not text.startswith("Loading "):
      return
    name = text[len("Loading "):].rstrip(".")
    if name not in self.chips:
      return
    reached = True
    for topic in self.topic_names:
      chip = self.chips[topic]
      icon = chip.content
      if topic == name:
        chip.bgcolor, chip.opacity, chip.scale = GOLD, 1, 1.15
        chip.border = ft.Border.all(1, GOLD)
        icon.color = INK
        reached = False
      elif reached:
        self._done_chip(chip)
    self._update(*self.chips.values())

  def _done_chip(self, chip):
    chip.bgcolor, chip.opacity, chip.scale = CREAM, 1, 1
    chip.border = ft.Border.all(1, CREAM)
    chip.content.color = INK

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
    # 1) the logo spins in, alone in the middle
    self.plate.opacity = 1
    self.plate.scale = LOGO_START_SCALE
    self.plate.rotate = ft.Rotate(0)
    self._refresh()
    await asyncio.sleep(LOGO_POP_MS / 1000 + LOGO_HOLD)
    # 2) the ribbon unfolds from the fold line while the logo glides home
    self._open(self.halves[0])
    self.plate.left, self.plate.top, self.plate.scale = LEFT, BRAND_Y, 1
    self._refresh()
    if len(self.halves) > 1:
      await asyncio.sleep(RIGHT_DELAY)
      self._open(self.halves[1])
      self._refresh()
    await asyncio.sleep(max(UNFOLD_MS, LOGO_MOVE_MS) / 1000 * 0.7)
    # 3) the name types in, letter by letter, then the version and tagline
    for letter in self.letters:
      letter.opacity, letter.offset = 1, ft.Offset(0, 0)
      self._update(letter)
      await asyncio.sleep(LETTER_GAP)
    self.version.opacity, self.version.offset = 1, ft.Offset(0, 0)
    self.tagline.opacity, self.tagline.offset = 1, ft.Offset(0, 0)
    self._refresh()
    await asyncio.sleep(0.2)
    # 4) the loader, then the right panel one part at a time
    self.loader.opacity, self.loader.offset = 1, ft.Offset(0, 0)
    self._refresh()
    for part in self.panel_parts:
      part.opacity = 1
      part.offset = ft.Offset(0, 0)
      self._update(part)
      await asyncio.sleep(0.09)
    for part in (self.tip, self.copyright):
      part.opacity = 1
    self._refresh()
    # 5) the effects that run while the app loads
    for effect in (self._ripple, self._sweep, self._count, self._sort):
      self._spawn(effect)

  def progress(self, fraction, text=None):
    """Move the bar to `fraction` (0 to 1) and show `text` above it."""
    self.shown = max(self.shown, min(1.0, fraction))
    self.fill.width = BAR_W * self.shown
    if text is not None:
      self.status.content = self._status_text(text)
      self._light_topic(text)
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
    for chip in self.chips.values():
      self._done_chip(chip)
    self.progress(1.0, "Ready. Let's learn!")
    await asyncio.sleep(max(0.0, MIN_SHOW_SECONDS - (time.time() - self.t0))
                        + BAR_MS / 1000 + 0.35)
    self.counted = self.shown = 1.0
    self.percent.value = "100%"
    self.alive = False
    if handoff is not None:
      await handoff()
      return
    self.view.opacity = 0
    self._refresh()
    await asyncio.sleep(0.5)
    self.remove()
