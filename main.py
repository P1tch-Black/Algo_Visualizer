import asyncio
import ctypes
import json
import os
import sys
import time
from ctypes import wintypes

import flet as ft

import about_page
from about_page import build_about, build_help_overlay
from home_page import build_home
from topics import TOPICS
import neo_ui
import palette
from theme import apply_theme, match_theme
from tour import build_tour
import splash as splash_look
from splash import Splash, SPLASH_H, SPLASH_SHAPE, SPLASH_W
from neo_ui import (
    BASE,
    _is_hover,
    TEXT_PRIMARY,
    neo_card,
    neo_nav_item,
    raised_shadow,
    set_nav_active,
)

WINDOW_TITLE = "AlgoLens - Data Structures & Algorithms Visualizer"

# Folder that holds your images (the "Images" folder next to this file).
ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Images")

# Window/taskbar icon (replaces the Flet logo). Must be a .ico file.
ICON_PATH = os.path.join(ASSETS_DIR, "app_icon2.ico")

# Put your logo's file name here, e.g. "algolens_logo.png".
# Leave it as None to auto-detect: the first image with "logo" in its name,
# otherwise the first image found in the Images folder.
LOGO_FILE = "Logo2.png"

# True: build every topic page behind the splash screen so each opens
# instantly later. False: build pages when first opened (faster launch).
PRELOAD_TOPICS = True

# True: the splash is a frameless window with a see-through background, so
# the ribbon picture's own soft edges show. False: the older way, where
# Windows cuts the window to SPLASH_SHAPE (hard, jagged edges). Use False
# only if the splash shows a black box around the ribbon on some PC.
TRANSPARENT_SPLASH = True

# Optional: a light-colored version of your logo to show in dark mode, e.g.
# "logo_light.png" (in the Images folder). Leave as None to keep the same logo.
LOGO_FILE_DARK = "Logo2.png"

# ---------------------------------------------------------
# Sidebar animation settings
# ---------------------------------------------------------
SLIDE_MS = 500        # main panel sliding right to make room (slow = bigger)
DROP_MS = 380         # the maroon sidebar sliding out from behind the logo
SIDEBAR_WIDTH = 250   # width of the full sidebar card (icons + labels)
RAIL_WIDTH = 76       # width of the icons-only maroon rail
PILL_HEIGHT = 50      # the logo + topic name pill on topic pages
PILL_GAP = 22         # space under the pill
PILL_LOGO = 38        # the logo circle in the pill
PILL_INSET = 6        # space between the pill's edge and its logo circle
# How far down the pill sits: centered on the top bar's line, like the
# algorithm switcher and the theme / help pill.
PILL_TOP = PILL_GAP / 2
LOGO_SHADOW_ON_RAIL = "#59000000"  # 35% black: the logo's shadow over the red rail
# The pill's left edge, chosen so its logo sits centered over the rail.
PILL_LEFT = RAIL_WIDTH / 2 - (PILL_INSET + PILL_LOGO / 2)
SIDEBAR_GAP = 20      # gap between the sidebar and the main panel

# Window size. The app opens at SCREEN_SHARE of the free screen area, so it
# uses a big screen well: never smaller than APP_SIZE nor bigger than
# MAX_APP_SIZE, and always fitting the screen (e.g. a 1366 x 768 laptop, or
# 125% display scaling), so the playback dock is never off-screen. It can't
# be resized below MIN_SIZE (the smallest size the page layouts handle
# well), unless the screen itself is smaller than that.
APP_SIZE = (1150, 750)
MAX_APP_SIZE = (1680, 1050)
SCREEN_SHARE = 0.82
MIN_SIZE = (1150, 680)
WINDOW_FRAME = (16, 40)   # room for the title bar and the window border

# Page transition: the old page fades out, the new one fades in while
# sliding up a little. Set PAGE_FADE_OUT_MS to 0 to switch instantly.
PAGE_FADE_OUT_MS = 110
PAGE_FADE_IN_MS = 240
PAGE_SLIDE = 0.015    # how far the new page slides (fraction of its height)
HOVER_OPEN_DELAY = 0.12   # seconds the mouse must rest on the logo to open
HOVER_CLOSE_DELAY = 0.40  # grace period before closing after the mouse leaves


# ---------------------------------------------------------
# Saved settings (theme, last page, each topic's speed and code language).
# Stored in your user folder, not the project folder, so it never ends up
# on GitHub. Delete the file to go back to the defaults.
# ---------------------------------------------------------
SETTINGS_DIR = os.path.join(
    os.environ.get("APPDATA") or os.path.expanduser("~"), "AlgoLens"
)
SETTINGS_PATH = os.path.join(SETTINGS_DIR, "settings.json")


def load_settings():
  try:
    with open(SETTINGS_PATH, encoding="utf-8") as f:
      data = json.load(f)
    if isinstance(data, dict):
      data.setdefault("pages", {})
      return data
  except Exception:
    pass  # first launch, or the file is broken: start fresh
  return {"pages": {}}


def save_settings(data):
  try:
    os.makedirs(SETTINGS_DIR, exist_ok=True)
    with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
      json.dump(data, f, indent=2)
  except Exception:
    pass  # saving is a convenience; never crash the app over it


def find_logo_file():
  if LOGO_FILE:
    return LOGO_FILE
  try:
    images = [
        f for f in sorted(os.listdir(ASSETS_DIR))
        if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".svg"))
    ]
  except OSError:
    return None
  for f in images:
    if "logo" in f.lower():
      return f
  return images[0] if images else None

# Make this process DPI-aware so screen metrics aren't scaled down
# on laptops using 125% / 150% display scaling.
if sys.platform == "win32":
  try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
  except Exception:
    pass


# ---------------------------------------------------------
# Window helpers: icon + centering
# ---------------------------------------------------------
def set_window_icon(hwnd):
  """Replaces the Flet logo on the window with ICON_PATH (Windows only).
  If the file is missing, it does nothing and the default icon stays."""
  if sys.platform != "win32" or not os.path.exists(ICON_PATH):
    return
  try:
    user32 = ctypes.windll.user32
    user32.LoadImageW.restype = wintypes.HANDLE
    user32.SendMessageW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
    ]
    IMAGE_ICON, LR_LOADFROMFILE, LR_DEFAULTSIZE = 1, 0x0010, 0x0040
    WM_SETICON, ICON_SMALL, ICON_BIG = 0x0080, 0, 1

    big = user32.LoadImageW(
        None, ICON_PATH, IMAGE_ICON, 0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE
    )
    small = user32.LoadImageW(
        None, ICON_PATH, IMAGE_ICON, 16, 16, LR_LOADFROMFILE
    )
    if big:
      user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, big)
    if small:
      user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, small)
  except Exception:
    pass

# Title bar colors (Windows 11 only; Windows 10 ignores these safely)
TITLE_BAR_COLOR = palette.LIGHT["BASE"]        # bar background (the page)
TITLE_BAR_TEXT = palette.LIGHT["TEXT_PRIMARY"]  # title text
TITLE_BAR_BORDER = palette.LIGHT["DIVIDER"]     # thin window outline
TITLE_BAR_DARK = False        # True if the bar is dark (makes the buttons white)

# For a maroon bar instead, use:
# TITLE_BAR_COLOR = "#801414"
# TITLE_BAR_TEXT = "#FAF7F2"
# TITLE_BAR_BORDER = "#801414"
# TITLE_BAR_DARK = True


def style_title_bar(hwnd):
  """Colors the native title bar using the Windows DWM API."""
  if sys.platform != "win32":
    return

  def to_colorref(hex_color):
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return r | (g << 8) | (b << 16)  # Windows wants 0x00BBGGRR

  try:
    dwm = ctypes.windll.dwmapi

    def set_attr(attr, value):
      v = ctypes.c_int(value)
      dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), ctypes.sizeof(v))

    set_attr(20, 1 if TITLE_BAR_DARK else 0)    # minimize/maximize/close icon color
    set_attr(35, to_colorref(TITLE_BAR_COLOR))   # bar color
    set_attr(36, to_colorref(TITLE_BAR_TEXT))    # title text color
    set_attr(34, to_colorref(TITLE_BAR_BORDER))  # window outline color
  except Exception:
    pass

# Title bar colors for each theme (the light ones are the values set above).
_LIGHT_BAR = (TITLE_BAR_COLOR, TITLE_BAR_TEXT, TITLE_BAR_BORDER, TITLE_BAR_DARK)
_DARK_BAR = (palette.DARK["BASE"], palette.DARK["TEXT_PRIMARY"],
             palette.DARK["BASE"], True)


def set_title_bar_theme(dark):
  """Re-colors the title bar when the theme changes (Windows 11)."""
  global TITLE_BAR_COLOR, TITLE_BAR_TEXT, TITLE_BAR_BORDER, TITLE_BAR_DARK
  (TITLE_BAR_COLOR, TITLE_BAR_TEXT, TITLE_BAR_BORDER, TITLE_BAR_DARK) = (
      _DARK_BAR if dark else _LIGHT_BAR
  )
  if sys.platform != "win32":
    return
  try:
    hwnd = ctypes.windll.user32.FindWindowW(None, WINDOW_TITLE)
    if hwnd:
      style_title_bar(hwnd)
  except Exception:
    pass


def _work_area():
  """The screen area free of the taskbar, in logical pixels, as
  (left, top, width, height), or None if it can't be read."""
  if sys.platform != "win32":
    return None
  try:
    user32 = ctypes.windll.user32
    work = wintypes.RECT()
    user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(work), 0)
    try:
      scale = user32.GetDpiForSystem() / 96.0
    except Exception:
      scale = 1.0
    return (work.left / scale, work.top / scale,
            (work.right - work.left) / scale,
            (work.bottom - work.top) / scale)
  except Exception:
    return None


def fit_to_screen(width, height):
  """(width, height) shrunk, if needed, to fit the free screen area (the
  title bar and window frame need about WINDOW_FRAME more pixels)."""
  area = _work_area()
  if area is None:
    return width, height
  _, _, area_w, area_h = area
  return (int(min(width, area_w - WINDOW_FRAME[0])),
          int(min(height, area_h - WINDOW_FRAME[1])))


def launch_size():
  """The size the app window opens at (see SCREEN_SHARE)."""
  area = _work_area()
  if area is None:
    return APP_SIZE
  _, _, area_w, area_h = area
  width = max(APP_SIZE[0], min(MAX_APP_SIZE[0], area_w * SCREEN_SHARE))
  height = max(APP_SIZE[1], min(MAX_APP_SIZE[1], area_h * SCREEN_SHARE))
  return fit_to_screen(width, height)


def get_centered_position(width: int, height: int):
  area = _work_area()
  if area is None:
    return None, None
  area_left, area_top, area_w, area_h = area
  left = area_left + (area_w - width) / 2
  top = area_top + (area_h - height) / 2
  return max(int(left), 0), max(int(top), 0)


# ---------------------------------------------------------
# Splash window shape (Windows). The app opens as a small window clipped to
# the loading_screen.png outline, with no title bar. When loading is done,
# the same window gets its title bar back and grows to the normal app size.
# ---------------------------------------------------------
GWL_STYLE = -16
WS_OVERLAPPEDWINDOW = 0x00CF0000   # title bar, frame, min / max / close
SWP_FLAGS = 0x0004 | 0x0010 | 0x0020   # keep order, don't activate, redraw frame


def _window_scale(hwnd):
  try:
    return ctypes.windll.user32.GetDpiForWindow(hwnd) / 96.0
  except Exception:
    return 1.0


def shape_as_splash(hwnd, shape):
  """Remove the title bar and frame, size the window to the splash and clip
  it to `shape` (corners as 0..1 fractions of the window)."""
  if sys.platform != "win32" or not hwnd:
    return
  try:
    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    scale = _window_scale(hwnd)
    w, h = round(SPLASH_W * scale), round(SPLASH_H * scale)
    style = user32.GetWindowLongW(hwnd, GWL_STYLE)
    user32.SetWindowLongW(hwnd, GWL_STYLE, style & ~WS_OVERLAPPEDWINDOW)
    work = wintypes.RECT()
    user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(work), 0)
    x = work.left + ((work.right - work.left) - w) // 2
    y = work.top + ((work.bottom - work.top) - h) // 2
    user32.SetWindowPos(hwnd, 0, x, y, w, h, SWP_FLAGS)
    points = [(round(px * w), round(py * h)) for px, py in shape]
    array = (wintypes.POINT * len(points))(*points)
    region = gdi32.CreatePolygonRgn(array, len(points), 1)
    user32.SetWindowRgn(hwnd, region, True)   # Windows owns the region now
  except Exception:
    pass  # no shape: the splash still shows, just in a normal window


def hide_window(hwnd):
  if sys.platform == "win32" and hwnd:
    try:
      ctypes.windll.user32.ShowWindow(hwnd, 0)   # SW_HIDE
    except Exception:
      pass


def restore_from_splash(hwnd):
  """Give the window its normal frame back (it is hidden while this runs)."""
  if sys.platform != "win32" or not hwnd:
    return
  try:
    user32 = ctypes.windll.user32
    user32.SetWindowRgn(hwnd, None, True)    # no more splash shape
    style = user32.GetWindowLongW(hwnd, GWL_STYLE)
    user32.SetWindowLongW(hwnd, GWL_STYLE, style | WS_OVERLAPPEDWINDOW)
    user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, SWP_FLAGS | 0x0002 | 0x0001)
  except Exception:
    pass


def show_window(hwnd):
  if sys.platform != "win32" or not hwnd:
    return
  try:
    ctypes.windll.user32.ShowWindow(hwnd, 5)   # SW_SHOW
    set_window_icon(hwnd)
    style_title_bar(hwnd)
  except Exception:
    pass


def fine_tune_center_win32(title: str, timeout: float = 5.0, splash_shape=None):
  """Finds the window, sets its icon and title bar color, and centers it.
  With splash_shape, it is shaped as the splash instead. Returns the window
  handle (0 if it wasn't found)."""
  if sys.platform != "win32":
    return 0
  user32 = ctypes.windll.user32
  hwnd = 0
  deadline = time.time() + timeout
  while time.time() < deadline:
    hwnd = user32.FindWindowW(None, title)
    if hwnd:
      break
    time.sleep(0.1)
  if not hwnd:
    return 0

  set_window_icon(hwnd)
  style_title_bar(hwnd) 
  if splash_shape:
    shape_as_splash(hwnd, splash_shape)
    return hwnd

  rect = wintypes.RECT()
  user32.GetWindowRect(hwnd, ctypes.byref(rect))
  win_w = rect.right - rect.left
  win_h = rect.bottom - rect.top
  work = wintypes.RECT()
  user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(work), 0)
  x = work.left + ((work.right - work.left) - win_w) // 2
  y = work.top + ((work.bottom - work.top) - win_h) // 2
  if abs(x - rect.left) > 8 or abs(y - rect.top) > 8:
    user32.SetWindowPos(hwnd, 0, x, y, 0, 0, 0x0001 | 0x0004)
  return hwnd


# ---------------------------------------------------------
# Topics live in the topics/ folder (one file each). To change a page's
# title, buttons or logic, edit its file there. To add or remove a topic,
# edit the TOPICS list in topics/__init__.py.
# ---------------------------------------------------------
VIEW_CONFIG = {t.NAME: (t.ICON, t.CONFIG) for t in TOPICS}


async def main(page: ft.Page):
  page.title = WINDOW_TITLE
  page.vertical_alignment = ft.MainAxisAlignment.CENTER
  page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
  page.bgcolor = BASE
  page.padding = ft.Padding.only(left=22, top=20, right=26, bottom=20)
  # The number bubble above a slider while you drag it: cream text on the
  # maroon bubble, so it reads well in light AND dark mode.
  try:
    slider_look = ft.SliderTheme(
        value_indicator_color=neo_ui.RAIL_COLOR,
        value_indicator_text_style=ft.TextStyle(
            color=neo_ui.RAIL_INK, weight=ft.FontWeight.BOLD),
    )
    page.theme = ft.Theme(slider_theme=slider_look)
    page.dark_theme = ft.Theme(slider_theme=slider_look)
  except Exception:
    pass  # older Flet without slider themes: keep the default bubble

  # The window opens as the small splash and grows to w_width x w_height
  # when loading is done (open_main_window, near the end). Both sizes are
  # kept within the screen, so nothing (like the playback dock) is cut off.
  w_width, w_height = launch_size()
  min_width, min_height = (min(MIN_SIZE[0], w_width),
                           min(MIN_SIZE[1], w_height))
  page.window.width = SPLASH_W
  page.window.height = SPLASH_H
  page.window.resizable = True
  # While the splash shows the minimum is small; open_main_window raises it
  # to min_width x min_height, so the layout never gets squeezed.
  page.window.min_width = 300
  page.window.min_height = 200

  left, top = get_centered_position(SPLASH_W, SPLASH_H)
  if left is not None:
    page.window.left = left
    page.window.top = top
  if TRANSPARENT_SPLASH:
    # No title bar or frame, and nothing painted behind the splash: only
    # the ribbon picture shows (open_main_window puts everything back).
    page.window.frameless = True
    page.window.bgcolor = ft.Colors.TRANSPARENT
    page.bgcolor = ft.Colors.TRANSPARENT

  # Splash / loading screen. main() is async on purpose: the awaits below
  # let the window draw between loading stages (a plain function would keep
  # the window frozen until everything is built, so the bar would jump).
  splash = Splash(page, logo=find_logo_file(),
                  topics=[(t.NAME, t.ICON) for t in TOPICS])
  splash.show()
  window = {"hwnd": 0}
  # Find the window (in a helper thread, so drawing isn't blocked), shape it
  # as the splash, and only then show it.
  window["hwnd"] = await asyncio.to_thread(
      fine_tune_center_win32, WINDOW_TITLE, 5.0,
      None if TRANSPARENT_SPLASH else SPLASH_SHAPE)
  page.window.visible = True
  page.update()
  await asyncio.sleep(0.4)   # let the first frame draw
  # The opening: the logo pops in, the ribbon unfolds, the texts follow.
  await splash.play_intro()
  await splash.step(0.05, "Starting up...")

  content_area = ft.Container(
      expand=True,
      opacity=1,
      offset=ft.Offset(0, 0),
      animate_opacity=ft.Animation(PAGE_FADE_IN_MS, ft.AnimationCurve.EASE_OUT),
      animate_offset=ft.Animation(PAGE_FADE_IN_MS, ft.AnimationCurve.EASE_OUT),
  )

  views = {}
  handles_by_view = {}
  topics_by_name = {topic.NAME: topic for topic in TOPICS}
  settings = load_settings()
  waiting_restore = []  # pages built before the window was shown

  def page_settings(view_name):
    return settings["pages"].setdefault(view_name, {})

  def restore_page(view_name):
    """Put back this page's saved speed and code language, and save them
    again whenever they change."""
    h = handles_by_view.get(view_name) or {}
    saved = page_settings(view_name)

    slider = h.get("speed_slider")
    if slider is not None:
      speed = saved.get("speed")
      if (isinstance(speed, (int, float))
          and slider.min <= speed <= slider.max):
        slider.value = speed
        if h.get("speed_changed"):
          h["speed_changed"]()   # the dock's "Speed 2×" label

      def on_speed_done(e, s=slider):
        page_settings(view_name)["speed"] = s.value
        save_settings(settings)

      slider.on_change_end = on_speed_done

    # The algorithm chips (Sorting, Linked List, Trees, Dijkstra's) and the
    # code language chips: remember each click, and re-select the saved one.
    for key, row_name in (("algo", "algo_row"), ("lang", "lang_row")):
      chip_row = h.get(row_name)
      if chip_row is None:
        continue
      for chip in chip_row.controls:
        label = getattr(neo_ui.inner_content(chip), "value", None)

        def remember(e, original=chip.on_click, label=label, key=key):
          original(e)
          page_settings(view_name)[key] = label
          save_settings(settings)

        chip.on_click = remember
      wanted = saved.get(key)
      for chip in chip_row.controls:
        if wanted and getattr(neo_ui.inner_content(chip), "value",
                              None) == wanted:
          chip.on_click(None)  # selects it, like a click
          break

  def ensure_view(view_name):
    """Topic pages are built the first time they are opened, so the app
    starts faster. A page built in dark mode is recolored to match."""
    if view_name in views:
      return
    topic = topics_by_name[view_name]
    views[view_name], handles_by_view[view_name] = topic.build(page)
    h = handles_by_view[view_name]
    match_theme([views[view_name]] + [c for c in (h.get("dock_center"),
                                                  h.get("help_button")) if c])
    if current["shown"]:
      restore_page(view_name)
    else:
      waiting_restore.append(view_name)  # done once the window is shown

  await splash.step(0.15, "Building the sidebar...")
  # Sidebar navigation
  nav_items = {}
  current = {"view": None, "token": 0, "shown": False}

  def show_now(view_name):
    content_area.content = views[view_name]
    for name, item in nav_items.items():
      set_nav_active(item, name == view_name)

  async def transition(view_name, token):
    # 1) fade the old page out (the sidebar button changes right away)
    for name, item in nav_items.items():
      set_nav_active(item, name == view_name)
    content_area.animate_opacity = ft.Animation(
        PAGE_FADE_OUT_MS, ft.AnimationCurve.EASE_IN)
    content_area.opacity = 0
    page.update()
    await asyncio.sleep(PAGE_FADE_OUT_MS / 1000)
    if token != current["token"]:
      return  # another page was picked meanwhile; that one takes over
    # 2) swap the page while invisible, placed slightly lower
    content_area.animate_offset = None
    content_area.offset = ft.Offset(0, PAGE_SLIDE)
    content_area.content = views[view_name]
    page.update()
    await asyncio.sleep(0.02)
    if token != current["token"]:
      return
    # 3) fade it in while it slides up into place
    content_area.animate_opacity = ft.Animation(
        PAGE_FADE_IN_MS, ft.AnimationCurve.EASE_OUT)
    content_area.animate_offset = ft.Animation(
        PAGE_FADE_IN_MS, ft.AnimationCurve.EASE_OUT)
    content_area.opacity = 1
    content_area.offset = ft.Offset(0, 0)
    page.update()

  def set_view(view_name):
    if view_name == current["view"]:
      return
    ensure_view(view_name)
    current["view"] = view_name
    current["token"] += 1
    settings["view"] = view_name
    if view_name in topics_by_name:
      settings["last_topic"] = view_name   # for Home's Continue card
    if view_name == "Home":
      refresh_home()
      match_theme([views["Home"]])  # the refreshed card follows dark mode
    if current["shown"]:
      save_settings(settings)
    neo_ui.stop_typing()  # the text box on the old page no longer has focus
    if view_name in topics_by_name:
      pill_title.value = view_name
      if not pill_state["tucked"]:
        pill.width = pill_full_width()
        pill_spacer.width = PILL_LEFT + pill.width
      h = handles_by_view.get(view_name) or {}
      top_center.content = h.get("dock_center")
    mode = "home" if view_name in HOME_LIKE else "topic"
    if not current["shown"]:
      place_for_mode(mode)   # before the window shows: no animation
      if mode == "home":
        topic_bar.visible = False
      else:
        rail_holder.visible = False
        pill_glow(True)
    elif mode != sb["mode"]:
      page.run_task(change_mode, mode, current["token"])
    elif mode == "home":
      # Home <-> About keep the same layout, so change_mode doesn't run;
      # fold a full (labels) sidebar back to icons the same way.
      page.run_task(fold_to_base, current["token"])
    if not current["shown"] or PAGE_FADE_OUT_MS <= 0:
      show_now(view_name)  # first page, before the window is shown
      if current["shown"]:
        page.update()
      return
    page.run_task(transition, view_name, current["token"])

  # ======================================================================
  # Sidebar (the maroon rail) and the topic pill
  # ----------------------------------------------------------------------
  #   Home / About : the rail is docked on the left, icons only, with the
  #                  logo as its top tile. Click the logo to show labels.
  #   Topic pages  : the rail folds up and a raised pill (logo + topic name)
  #                  appears top-left. Hover the pill: the rail drops down
  #                  over the page. Click it: the rail stays (with labels).
  # ======================================================================
  HOME_LIKE = ("Home", "About")

  # The logo in the pill's circle (it crowns the rail on every page).
  logo_file = find_logo_file()
  if logo_file:
    pill_logo = ft.Image(src=logo_file, width=28, height=28)
  else:
    pill_logo = ft.Icon(ft.Icons.MENU_ROUNDED, color=neo_ui.MAROON, size=17)

  async def logo_click(e):
    await on_logo_click(e)

  async def logo_hover(e):
    await on_logo_hover(e)

  async def name_hover(e):
    await on_name_hover(e)

  nav_col = ft.Column(
      [],   # the round logo (the pill's) crowns the rail on every page
      spacing=10,
      expand=True,
  )
  nav_entries = (
      [("Home", ft.Icons.HOME_ROUNDED)]
      + [(n, icon) for n, (icon, _) in VIEW_CONFIG.items()]
      + [("About", getattr(ft.Icons, "INFO_OUTLINE_ROUNDED",
                           ft.Icons.HOME_ROUNDED))]
  )
  for name, icon in nav_entries:

    def make_handler(n):
      return lambda e: set_view(n)

    item = neo_nav_item(name, icon, make_handler(name))
    nav_items[name] = item
    if name == "About":
      # A stretchy gap pushes About to the bottom of the sidebar.
      nav_col.controls.append(ft.Container(expand=True))
    nav_col.controls.append(item)

  # Dark mode button, at the very bottom of the sidebar.
  theme_state = {"dark": False}

  def on_theme_item(e):
    set_dark_mode(not theme_state["dark"])

  theme_item = neo_nav_item("Dark mode", ft.Icons.DARK_MODE_ROUNDED,
                            on_theme_item)
  nav_col.controls.append(theme_item)
  # Every sidebar entry whose label fades in and out (pages + dark mode).
  rail_items = dict(nav_items)
  rail_items["Dark mode"] = theme_item

  def rail_label(item):
    return neo_ui.inner_content(item).controls[1]

  def rail_shadow():
    """The rail's neomorphic shadow: dark below-right, and the light
    highlight only to the left (not above, where the logo sits)."""
    dark, light = raised_shadow(6, 12)
    light.offset = ft.Offset(light.offset.x, 0)
    return [dark, light]

  def fold(open_):
    """Open, or folded up to nothing at its top edge."""
    return ft.Scale(scale_x=1, scale_y=1 if open_ else 0,
                    alignment=ft.Alignment(0, -1))

  # The rail's buttons; they fade in once the rail has grown.
  rail_card = ft.Container(
      content=nav_col,
      padding=ft.Padding.symmetric(vertical=13, horizontal=13),
      expand=True,
      left=0, top=0, right=0, bottom=0,   # fills the rail (it is in a Stack)
      opacity=1,
      animate_opacity=ft.Animation(DROP_MS, ft.AnimationCurve.EASE_IN),
  )
  # The rail itself: maroon, rounded, raised. It floats over the page (a
  # Stack layer); a spacer of its width beside the page keeps it docked.
  # On topic pages it closes into a circle hidden exactly behind the pill's
  # logo, and opens by growing out of that circle (size, position and
  # corners all animate together), so it comes out of the logo's border.
  # "AlgoLens" beside the logo, like on the splash screen (cream "Algo",
  # gold "Lens"). It shows with the labels, when the sidebar is fully open.
  brand_letters = dict(size=22, weight=ft.FontWeight.BOLD,
                       font_family=splash_look.FONT, no_wrap=True)
  rail_brand = ft.Container(
      content=ft.Row([ft.Text("Algo", color=splash_look.CREAM,
                              **brand_letters),
                      ft.Text("Lens", color=splash_look.GOLD,
                              **brand_letters)],
                     spacing=0, tight=True),
      left=RAIL_WIDTH / 2 + PILL_LOGO / 2 + 14, top=PILL_TOP,
      height=PILL_HEIGHT, alignment=ft.Alignment(-1, 0),
      visible=False, opacity=0,
      animate_opacity=ft.Animation(180, ft.AnimationCurve.EASE_OUT))
  rail_holder = ft.Container(
      content=ft.Stack([rail_card, rail_brand], expand=True),
      left=0, top=0, bottom=0,
      width=RAIL_WIDTH,
      bgcolor=neo_ui.RAIL_COLOR,
      border_radius=24,
      shadow=rail_shadow(),   # raised out of the page, neomorphic
      clip_behavior=ft.ClipBehavior.ANTI_ALIAS,  # rounded, never square
      animate=ft.Animation(SLIDE_MS, ft.AnimationCurve.EASE_OUT_CUBIC),
      animate_position=ft.Animation(SLIDE_MS,
                                    ft.AnimationCurve.EASE_OUT_CUBIC),
  )
  left_slot = ft.Container(
      width=RAIL_WIDTH + SIDEBAR_GAP,
      animate=ft.Animation(SLIDE_MS, ft.AnimationCurve.EASE_IN_OUT),
  )

  # ------------------------------------------------------------ topic pill
  # The pill is a small stack: the topic name underneath, the logo circle on
  # top. When the rail opens, the name slides left behind the logo and the
  # pill shrinks to just the logo; when the rail folds away it slides back.
  # Hovering the LOGO opens the rail (it stays put while the pill shrinks);
  # clicking anywhere on the pill keeps the rail open.
  pill_logo_circle = ft.Container(
      content=pill_logo,
      width=PILL_LOGO,
      height=PILL_LOGO,
      border_radius=PILL_LOGO / 2,
      alignment=ft.Alignment(0, 0),
      left=PILL_INSET,
      top=(PILL_HEIGHT - PILL_LOGO) / 2,
      tooltip="Menu  (click: show / hide labels)",
      on_hover=logo_hover,
  )
  neo_ui.make_raised(pill_logo_circle, 3, 6)   # the logo sticks out of the pill
  pill_title = ft.Text("", size=15, weight=ft.FontWeight.BOLD,
                       color=TEXT_PRIMARY, no_wrap=True)
  pill_text = ft.Container(
      content=ft.Row(
          [
              pill_title,
              ft.Icon(getattr(ft.Icons, "KEYBOARD_ARROW_DOWN_ROUNDED",
                              ft.Icons.MENU_ROUNDED),
                      size=18, color=neo_ui.TEXT_MUTED),
          ],
          spacing=6,
          tight=True,
          vertical_alignment=ft.CrossAxisAlignment.CENTER,
      ),
      left=PILL_INSET + PILL_LOGO + 12,
      top=0,
      bottom=0,
      alignment=ft.Alignment(-1, 0),
      offset=ft.Offset(0, 0),
      opacity=1,
      animate_offset=ft.Animation(SLIDE_MS, ft.AnimationCurve.EASE_IN_OUT),
      animate_opacity=ft.Animation(SLIDE_MS, ft.AnimationCurve.EASE_IN_OUT),
      on_hover=name_hover,   # hovering the name opens the FULL sidebar
  )
  pill = ft.Container(
      content=ft.Stack([pill_text, pill_logo_circle]),  # logo drawn on top
      width=PILL_HEIGHT,
      height=PILL_HEIGHT,
      border_radius=PILL_HEIGHT / 2,
      clip_behavior=ft.ClipBehavior.HARD_EDGE,  # the name hides inside
      on_click=logo_click,
      animate=ft.Animation(SLIDE_MS, ft.AnimationCurve.EASE_IN_OUT),
  )
  neo_ui.make_raised(pill, 6, 12)
  neo_ui.hand_cursor(pill)
  pill_state = {"tucked": False}

  def pill_full_width():
    """Logo + gap + name + arrow (the name's width is estimated)."""
    name = pill_title.value or ""
    return round(PILL_INSET + PILL_LOGO + 12 + 9.2 * len(name) + 6 + 18 + 16)

  def tuck_pill(tucked):
    """Slide the name behind the logo (True) or back out (False)."""
    pill_state["tucked"] = tucked
    pill.width = PILL_HEIGHT if tucked else pill_full_width()
    pill_spacer.width = PILL_LEFT + pill.width
    pill_text.offset = ft.Offset(-1.3 if tucked else 0, 0)
    pill_text.opacity = 0 if tucked else 1

  def pill_glow(on):
    """The pill's neomorphic look, on the cream page (on=True) or over the
    red rail (on=False). The page's shadow colors are light beige, which
    reads as a glow on red, so over the rail the pill's cream background
    fades away (no cream ring around the logo) and the logo keeps only a
    soft, truly dark shadow."""
    if on:
      pill.bgcolor = neo_ui.BASE
      pill.shadow = raised_shadow(6, 12)
      pill_logo_circle.shadow = raised_shadow(3, 6)
    else:
      pill.bgcolor = ft.Colors.TRANSPARENT
      pill.shadow = None
      pill_logo_circle.shadow = [ft.BoxShadow(
          blur_radius=8, spread_radius=0, color=LOGO_SHADOW_ON_RAIL,
          offset=ft.Offset(0, 3))]
  # The page's algorithm switcher goes in the middle of the top bar and
  # its "?" on the right (set in set_view for each topic page).
  top_center = ft.Container(expand=True, alignment=ft.Alignment(0, 0))

  # Right of the top bar: a raised pill with the theme button and "?".
  def top_button(icon, tooltip, on_click):
    btn = ft.Container(
        content=ft.Icon(icon, size=18, color=TEXT_PRIMARY),
        width=38, height=38, border_radius=19,
        alignment=ft.Alignment(0, 0),
        tooltip=tooltip, on_click=on_click, ink=True,
    )
    neo_ui.add_press_effect(btn)
    return neo_ui.hand_cursor(btn)

  top_theme_btn = top_button(ft.Icons.DARK_MODE_ROUNDED, "Dark mode",
                             lambda e: set_dark_mode(not theme_state["dark"]))
  top_help_btn = top_button(
      getattr(ft.Icons, "QUESTION_MARK_ROUNDED", ft.Icons.HELP_OUTLINE),
      "Help & shortcuts  (?)", lambda e: hooks["help"]())
  top_right = ft.Container(
      content=ft.Row([top_theme_btn, top_help_btn], spacing=4, tight=True),
      height=PILL_HEIGHT,
      padding=ft.Padding.symmetric(horizontal=7),
      border_radius=PILL_HEIGHT / 2,
  )
  neo_ui.make_raised(top_right, 6, 12)
  # The pill floats ABOVE the rail (its own top layer), so the rail can
  # slide out from behind the logo. Its left edge centers the logo over the
  # rail. The top bar keeps an empty spacer of the pill's size.
  pill_layer = ft.Container(
      content=pill,
      left=PILL_LEFT,
      top=PILL_TOP,
      visible=False,
      opacity=0,
      animate_opacity=ft.Animation(SLIDE_MS, ft.AnimationCurve.EASE_OUT),
  )
  pill_spacer = ft.Container(
      width=PILL_LEFT + PILL_HEIGHT,
      height=PILL_HEIGHT,
      animate=ft.Animation(SLIDE_MS, ft.AnimationCurve.EASE_IN_OUT),
  )
  topic_bar = ft.Container(
      content=ft.Row([pill_spacer, top_center, top_right],
                     vertical_alignment=ft.CrossAxisAlignment.CENTER),
      height=0,
      opacity=0,
      visible=False,
      animate=ft.Animation(SLIDE_MS, ft.AnimationCurve.EASE_IN_OUT),
      animate_opacity=ft.Animation(SLIDE_MS, ft.AnimationCurve.EASE_OUT),
  )

  main_panel = neo_card(content_area, padding=25, expand=True)

  # ------------------------------------------------------- rail behaviour
  # Levels: CLOSED (folded up) < RAIL (icons only) < FULL (icons + labels)
  CLOSED, RAIL, FULL = 0, 1, 2
  sb = {
      "mode": "home",       # "home" (docked rail) or "topic" (pill)
      "level": RAIL,        # what is currently on screen
      "want": RAIL,         # what we want to be on screen
      "running": False,     # an animation is in progress
      "pinned": False,      # opened by a click, so it ignores mouse-leave
      "over_logo": False,
      "over_sidebar": False,
      "suppress": False,    # ignore hover right after a click-to-close
      "token": 0,           # cancels pending open/close timers
  }

  def base_level():
    """Where the rail rests: docked on Home, folded away on topics."""
    return RAIL if sb["mode"] == "home" else CLOSED

  # Labels start hidden because the rail starts out icons-only.
  for nav_item in rail_items.values():
    label = rail_label(nav_item)
    label.visible = False
    nav_item.tooltip = label.value
    try:
      label.opacity = 0
      label.animate_opacity = ft.Animation(180, ft.AnimationCurve.EASE_OUT)
    except Exception:
      pass  # no fade on this Flet version; labels just appear/disappear

  async def step(seconds):
    """Update the page, wait, then update once more. The second update
    nudges the window to keep drawing frames so the animation can't stall."""
    page.update()
    await asyncio.sleep(0.03)
    page.update()
    await asyncio.sleep(seconds)

  def faders():
    return [rail_label(item) for item in rail_items.values()] + [rail_brand]

  async def show_labels():
    for nav_item in rail_items.values():
      nav_item.tooltip = None
    for label in faders():
      label.visible = True
      try:
        label.opacity = 0
      except Exception:
        pass
    await step(0.03)
    for label in faders():
      try:
        label.opacity = 1
      except Exception:
        pass
    await step(0.18)

  async def hide_labels():
    for label in faders():
      try:
        label.opacity = 0
      except Exception:
        pass
    await step(0.18)
    for label in faders():
      label.visible = False
    for nav_item in rail_items.values():
      nav_item.tooltip = rail_label(nav_item).value
    await step(0)

  def stack_height():
    """Height of the app area (the window minus the page padding)."""
    h = getattr(page, "height", None)
    if not isinstance(h, (int, float)) or h <= 0:
      h = (getattr(page.window, "height", None) or 750) - 40
    return h - 40   # page padding: 20 top + 20 bottom

  def drop(open_):
    """Grow the rail out of the logo (True) or shrink it back into it
    (False). Closed, it is a circle exactly the logo's size, right behind
    the logo, so it seems to come out of the logo's border."""
    if open_:
      rail_holder.left = 0
      rail_holder.top = 0
      rail_holder.bottom = 0
      rail_holder.width = (SIDEBAR_WIDTH if sb.get("level") == FULL
                           else RAIL_WIDTH)
      rail_holder.border_radius = 24
    else:
      top = PILL_TOP + (PILL_HEIGHT - PILL_LOGO) / 2   # right behind the logo
      rail_holder.left = PILL_LEFT + PILL_INSET
      rail_holder.top = top
      rail_holder.bottom = max(0, stack_height() - top - PILL_LOGO)
      rail_holder.width = PILL_LOGO
      rail_holder.border_radius = PILL_LOGO / 2
    rail_card.opacity = 1 if open_ else 0

  def widen(full):
    # The rail is docked: the page moves over to make room (on Home and on
    # topic pages alike), so the drawing resizes instead of being covered.
    rail_holder.width = SIDEBAR_WIDTH if full else RAIL_WIDTH
    left_slot.width = rail_holder.width + SIDEBAR_GAP

  async def sync_sidebar():
    """Moves one level at a time until the rail matches sb["want"]."""
    if sb["running"]:
      return
    sb["running"] = True
    try:
      while sb["level"] != sb["want"]:
        level, want = sb["level"], sb["want"]
        if want > level:
          if level == CLOSED:
            # A folded rail is hidden so it can't block clicks on the page.
            pill_glow(False)         # no halo once red is behind the logo
            rail_holder.visible = True
            await step(0)
            drop(True)               # grows out of the logo...
            left_slot.width = RAIL_WIDTH + SIDEBAR_GAP   # ...the page moves
            tuck_pill(True)          # ...and the name slides behind the logo
            await step(max(DROP_MS, SLIDE_MS) / 1000)
            sb["level"] = RAIL
          else:
            widen(True)
            await step(SLIDE_MS / 1000)
            await show_labels()
            sb["level"] = FULL
        else:
          if level == FULL:
            await hide_labels()
            widen(False)
            await step(SLIDE_MS / 1000)
            sb["level"] = RAIL
          else:
            drop(False)              # folds back up into the logo
            left_slot.width = 0      # the page takes the space back
            tuck_pill(False)         # the name slides back out
            await step(max(DROP_MS, SLIDE_MS) / 1000)
            rail_holder.visible = False
            pill_glow(True)          # the rail is gone: highlight back
            page.update()
            sb["level"] = CLOSED
    finally:
      sb["running"] = False

  def place_for_mode(mode):
    """Sets everything for Home ("home") or a topic page ("topic") at once;
    the animations on each control make it a smooth change."""
    sb["mode"] = mode
    home = mode == "home"
    topic_bar.visible = True
    topic_bar.height = 0 if home else PILL_HEIGHT + PILL_GAP
    topic_bar.opacity = 0 if home else 1
    # The rail always starts at the very top, its top part behind the round
    # logo, so its icons start below the logo. The logo is the same on every
    # page and never moves: on Home the pill is tucked (just the logo, on the
    # docked rail); on topics the name slides out of it.
    rail_holder.top = 0
    rail_card.padding = ft.Padding.only(left=13, right=13, bottom=13,
                                        top=PILL_TOP + PILL_HEIGHT + 14)
    pill_layer.visible = True
    pill_layer.opacity = 1
    rail_holder.width = RAIL_WIDTH
    left_slot.width = RAIL_WIDTH + SIDEBAR_GAP if home else 0
    # Home: the page sits on a raised card. Topics: no card; the page's own
    # sunken stage and floating dock are the surfaces.
    main_panel.padding = 25 if home else 0
    main_panel.shadow = raised_shadow(6, 12) if home else None
    tuck_pill(home)    # Home: just the logo; topics: the name slides out
    pill_glow(False)   # over the rail (or while it shrinks into the logo)
    # Set the new level BEFORE sizing the rail: a rail that was open with
    # labels must come back as icons only (not stay wide over the page).
    sb["level"] = sb["want"] = RAIL if home else CLOSED
    drop(home)

  async def change_mode(mode, token):
    # wait for any rail animation, then fold/unfold with the page change
    while sb["running"]:
      await asyncio.sleep(0.03)
    if token != current["token"]:
      return
    sb["running"] = True
    try:
      sb["pinned"] = False
      outside_catcher.visible = False
      sb["token"] += 1
      if sb["level"] == FULL:
        await hide_labels()
      if mode == "home" and not rail_holder.visible:
        rail_holder.visible = True   # show it folded, then unfold it
        await step(0)
      place_for_mode(mode)
      await step(max(SLIDE_MS, DROP_MS) / 1000)
      if mode == "home":
        topic_bar.visible = False   # fully collapsed: take it out of the way
      else:
        rail_holder.visible = False  # folded away: don't block the page
        pill_glow(True)
      page.update()
    finally:
      sb["running"] = False

  async def fold_to_base(token):
    """After a page change that keeps the layout (Home <-> About): a sidebar
    opened to full size folds back to where it rests (icons on Home)."""
    while sb["running"]:
      await asyncio.sleep(0.03)
    if token != current["token"]:
      return
    if sb["level"] <= base_level() and not sb["pinned"]:
      return   # already resting
    sb["pinned"] = False
    outside_catcher.visible = False
    sb["token"] += 1        # cancels a pending hover open/close
    sb["want"] = base_level()
    await sync_sidebar()
    page.update()

  def is_hovering():
    return sb["over_logo"] or sb["over_sidebar"]

  async def open_after_delay(target=RAIL):
    """Logo hover opens the icons (RAIL); name hover opens labels (FULL)."""
    sb["token"] += 1
    token = sb["token"]
    await asyncio.sleep(HOVER_OPEN_DELAY)
    if token == sb["token"] and is_hovering() and not sb["suppress"]:
      if sb["want"] < target:
        sb["want"] = target
      await sync_sidebar()

  async def close_after_delay():
    sb["token"] += 1
    token = sb["token"]
    await asyncio.sleep(HOVER_CLOSE_DELAY)
    # Let an opening rail finish first: the name slides away under the
    # mouse while the rail is still growing toward it, so only decide once
    # the rail has reached its size (moving onto it cancels the close).
    while sb["running"] and token == sb["token"]:
      await asyncio.sleep(0.03)
    if token == sb["token"] and not is_hovering() and not sb["pinned"]:
      sb["want"] = base_level()
      await sync_sidebar()

  async def on_logo_hover(e):
    sb["over_logo"] = _is_hover(e)
    if sb["over_logo"]:
      # Topics: the rail drops out of the logo, then extends to its full
      # size with labels (same two-step animation as before). Home: the
      # rail is already docked as icons; a click shows the labels.
      await open_after_delay(FULL if sb["mode"] == "topic" else RAIL)
    else:
      sb["suppress"] = False
      await close_after_delay()

  async def on_name_hover(e):
    # Only the visible name counts (on Home it is tucked behind the logo).
    hovering = _is_hover(e) and not pill_state["tucked"]
    sb["over_logo"] = hovering
    if hovering:
      await open_after_delay(FULL)
    elif not _is_hover(e):
      sb["suppress"] = False
      await close_after_delay()

  async def on_sidebar_hover(e):
    # Staying over the rail keeps it open, so you can reach its buttons.
    sb["over_sidebar"] = _is_hover(e)
    if sb["over_sidebar"]:
      sb["token"] += 1  # cancels a pending close
    else:
      await close_after_delay()

  async def on_logo_click(e):
    sb["token"] += 1
    if sb["pinned"]:
      sb["pinned"] = False
      sb["suppress"] = True  # the mouse is still on the logo: don't reopen
      sb["want"] = base_level()
    else:
      sb["pinned"] = True
      sb["want"] = FULL
    outside_catcher.visible = sb["pinned"]
    await sync_sidebar()

  rail_holder.on_hover = on_sidebar_hover

  # Click outside a pinned sidebar: it folds back (icons on Home, closed on
  # topics). An invisible layer covers the page, under the sidebar and the
  # logo, only while the sidebar is pinned. That first click just closes
  # the sidebar; it doesn't also press whatever was under the mouse.
  async def on_outside_click(e):
    outside_catcher.visible = False
    if not sb["pinned"]:
      page.update()
      return
    sb["pinned"] = False
    sb["token"] += 1
    sb["want"] = base_level()
    await sync_sidebar()

  outside_catcher = ft.Container(
      content=None,
      left=0, top=0, right=0, bottom=0,   # covers the whole app
      bgcolor="#01000000",   # almost fully see-through, but still clickable
      visible=False,
      on_click=on_outside_click,
  )

  # ------------------------------------------------------------- pages
  # filled in once the help card and the tour exist
  hooks = {"help": lambda: None, "tour": lambda: None}

  def recent_topic():
    """(topic, "Bubble · Python") for Home's Continue card, or None."""
    topic = settings.get("last_topic")
    if topic not in topics_by_name:
      return None
    saved = settings["pages"].get(topic, {})
    algo = saved.get("algo")
    if not algo:   # not changed yet: the page's first (default) choice
      choices = getattr(topics_by_name[topic], "CONFIG", {}).get("algorithms")
      algo = choices[0] if choices else None
    lang = saved.get("lang") or "Python"   # every page starts on Python
    detail = " · ".join(x for x in (algo, lang) if x)
    return topic, detail

  await splash.step(0.35, "Building Home...")
  views["Home"], refresh_home = build_home(
      VIEW_CONFIG, set_view,
      on_help=lambda: hooks["help"](),
      get_recent=recent_topic,
      on_tour=lambda: hooks["tour"](),
  )
  # Home's layout follows the window width: start with the width the window
  # will open at (it is still splash-sized now), then follow every resize.
  # (Set before the topics are built: the Queues page adds its own resize
  # handler after this one.)
  fit_home = views["Home"].data["fit"]
  fit_home(w_width - WINDOW_FRAME[0])

  def on_resize(e):
    if current["shown"] and fit_home(page.width) and current["view"] == "Home":
      page.update()

  page.on_resize = on_resize
  views["About"] = build_about()
  if PRELOAD_TOPICS:
    count = len(topics_by_name)
    for i, name in enumerate(topics_by_name):
      await splash.step(0.45 + 0.4 * i / count, f"Loading {name}...")
      ensure_view(name)
  await splash.step(0.88, "Restoring your settings...")
  # Open the page you were on last time (Home on the first launch).
  start_view = settings.get("view")
  if start_view not in views and start_view not in topics_by_name:
    start_view = "Home"
  set_view(start_view)

  def top_bar_parts():
    """Each page's switcher and "?" (only one page's are on screen)."""
    parts = []
    for h in handles_by_view.values():
      parts += [c for c in (h.get("dock_center"), h.get("help_button")) if c]
    return parts

  def on_theme_toggle(dark):
    apply_theme(
        "dark" if dark else "light",
        page,
        [root, help_overlay, tour_overlay] + list(views.values())
        + top_bar_parts(),
    )
    set_title_bar_theme(dark)
    settings["dark"] = dark
    save_settings(settings)
    if LOGO_FILE_DARK and logo_file and isinstance(pill_logo, ft.Image):
      pill_logo.src = LOGO_FILE_DARK if dark else logo_file
      page.update()

  def set_dark_mode(dark):
    """The sidebar's moon/sun button: switches the theme and its own look."""
    theme_state["dark"] = dark
    icon, label = neo_ui.inner_content(theme_item).controls
    neo_ui._set_icon(icon, ft.Icons.LIGHT_MODE_ROUNDED if dark
                     else ft.Icons.DARK_MODE_ROUNDED)
    label.value = "Light mode" if dark else "Dark mode"
    if not label.visible:
      theme_item.tooltip = label.value
    # the same button in the topic pages' top bar
    neo_ui._set_icon(neo_ui.inner_content(top_theme_btn),
                     ft.Icons.LIGHT_MODE_ROUNDED if dark
                     else ft.Icons.DARK_MODE_ROUNDED)
    top_theme_btn.tooltip = label.value
    on_theme_toggle(dark)

  # Help card (opened by the ? buttons, the ? key or F1).
  help_overlay, show_help, hide_help, help_open = build_help_overlay()
  hooks["help"] = lambda: page.run_task(show_help)  # Home's Shortcuts button
  neo_ui.HELP["open"] = hooks["help"]                # the topics' "?" buttons

  # The first-run tour (tour.py): it opens by itself once, after the splash,
  # and again from Help or Home's "Take the tour".
  def tour_done():
    if not settings.get("tour_done"):
      settings["tour_done"] = True
      save_settings(settings)

  tour_overlay, show_tour, hide_tour, tour_open, tour_key = build_tour(
      on_done=tour_done,
      start_topic=lambda: set_view(TOPICS[0].NAME),
      topics=[(t.NAME, t.ICON) for t in TOPICS],
      first_topic=TOPICS[0].NAME, logo=find_logo_file())
  tour_overlay.data["attach"](page)
  hooks["tour"] = lambda: page.run_task(show_tour)
  about_page.set_tour_hook(hooks["tour"])            # Help's "Take the tour"

  # The page: [spacer | pill bar over the main panel], with the rail floating
  # on top at the left.
  base = ft.Column(
      [
          topic_bar,   # full width, so the pill stays put as the page moves
          ft.Row(
              [left_slot, main_panel],
              expand=True,
              spacing=0,
              vertical_alignment=ft.CrossAxisAlignment.STRETCH,
          ),
      ],
      spacing=0,
      expand=True,
      horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
  )
  root = ft.Stack([base, outside_catcher, rail_holder, pill_layer],
                  expand=True)
  if TRANSPARENT_SPLASH:
    root.visible = False   # the window is see-through: show it at handoff
  await splash.step(0.94, "Almost ready...")
  page.overlay.append(help_overlay)
  page.overlay.append(tour_overlay)
  page.add(root)
  current["shown"] = True
  neo_ui.start_marquees(page)   # long placeholders slide to show their end

  # Saved settings that need the window on screen.
  # (With the see-through splash, dark mode is switched on at the handoff:
  # switching now would paint the page color behind the ribbon.)
  if settings.get("dark") and not TRANSPARENT_SPLASH:
    set_dark_mode(True)
  for view_name in waiting_restore:
    restore_page(view_name)
  waiting_restore.clear()
  page.update()

  async def open_main_window():
    """Loading is done: the splash window becomes the normal app window
    (hidden for a moment while it changes, like Photoshop's splash)."""
    hwnd = window["hwnd"]
    hide_window(hwnd)
    splash.remove()
    if TRANSPARENT_SPLASH:
      page.window.frameless = False   # the title bar and frame come back
      page.window.bgcolor = neo_ui.BASE
      page.bgcolor = neo_ui.BASE      # the page color again
      root.visible = True
      if settings.get("dark"):
        set_dark_mode(True)           # recolors the page for dark mode too
    else:
      restore_from_splash(hwnd)
    page.window.min_width = min_width
    page.window.min_height = min_height
    page.window.width = w_width
    page.window.height = w_height
    big_left, big_top = get_centered_position(w_width, w_height)
    if big_left is not None:
      page.window.left = big_left
      page.window.top = big_top
    page.update()
    await asyncio.sleep(0.4)   # let the new size and the page settle
    show_window(hwnd)
    if not settings.get("tour_done"):   # the very first start: the tour
      await asyncio.sleep(0.6)
      await show_tour()

  page.run_task(splash.finish, open_main_window)

  # Keyboard shortcuts for the topic pages (ignored while typing in a box):
  #   Space        play / pause
  #   Right arrow  one step       Left arrow  one step back
  #   R            reset
  #   ? or F1      help card      Esc  close it
  async def on_key(e):
    key = getattr(e, "key", "") or ""
    name = "space" if key == " " else key.replace(" ", "").lower()
    if tour_open():   # the tour takes the keys (← → Enter Esc)
      await tour_key(name)
      return
    if neo_ui.about_card_open():   # the (i) "About this algorithm" card
      if name == "escape":
        neo_ui.close_about_card()
      return  # the page behind the card ignores keys
    if help_open():
      if name in ("escape", "f1", "?") or (name == "/" and getattr(e, "shift", False)):
        await hide_help()
      return  # the app behind the help card ignores keys
    if name == "f1":
      await show_help()
      return
    # Ctrl + / Ctrl - / Ctrl 0: bigger, smaller or 100% code (any page, also
    # while typing; browsers use the same keys for zoom).
    if getattr(e, "ctrl", False) and not getattr(e, "alt", False):
      zoom_keys = {"=": 1, "+": 1, "numpadadd": 1, "add": 1,
                   "-": -1, "numpadsubtract": -1, "subtract": -1, "minus": -1}
      if name in zoom_keys:
        neo_ui.zoom_code_by(zoom_keys[name])
        return
      if name in ("0", "numpad0", "digit0"):
        neo_ui.set_code_zoom(neo_ui.CODE_ZOOM_DEFAULT)
        return
    if neo_ui.is_typing():
      return
    if any(getattr(e, m, False) for m in ("ctrl", "alt", "meta")):
      return  # leave Ctrl+R, Alt+..., etc. alone
    if name == "?" or (name == "/" and getattr(e, "shift", False)):
      await show_help()
      return
    h = handles_by_view.get(current["view"])
    if not h or "playback" not in h:
      return  # Home and About pages
    playback = h["playback"]
    if name == "space":
      running = h.get("is_running", lambda: False)()
      button = playback["pause" if running else "play"]
    elif name == "arrowright":
      button = playback["step"]
    elif name == "arrowleft":
      button = playback.get("back")
      if button is None or not getattr(button, "visible", True):
        return  # this page has no step back yet
    elif name == "r":
      button = playback["reset"]
    else:
      return
    result = button.on_click(e)
    if asyncio.iscoroutine(result):
      await result

  page.on_keyboard_event = on_key



if __name__ == "__main__":
  ft.run(main, view=ft.AppView.FLET_APP_HIDDEN, assets_dir=ASSETS_DIR)