import asyncio
import ctypes
import json
import os
import sys
import threading
import time
from ctypes import wintypes

import flet as ft

from about_page import build_about, build_help_overlay
from home_page import build_home
from topics import TOPICS
import neo_ui
from theme import apply_theme, build_theme_switch, match_theme
from neo_ui import (
    BASE,
    DIVIDER,
    _is_hover,
    TEXT_PRIMARY,
    ACCENT,
    neo_card,
    neo_header,
    neo_icon_button,
    neo_nav_item,
    raised_shadow,
    set_nav_active,
)

WINDOW_TITLE = "AlgoLens - Data Structures & Algorithms Visualizer"

# Folder that holds your images (the "Images" folder next to this file).
ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Images")

# Window/taskbar icon (replaces the Flet logo). Must be a .ico file.
ICON_PATH = os.path.join(ASSETS_DIR, "app_icon.ico")

# Put your logo's file name here, e.g. "algolens_logo.png".
# Leave it as None to auto-detect: the first image with "logo" in its name,
# otherwise the first image found in the Images folder.
LOGO_FILE = None

# Optional: a light-colored version of your logo to show in dark mode, e.g.
# "logo_light.png" (in the Images folder). Leave as None to keep the same logo.
LOGO_FILE_DARK = None

# ---------------------------------------------------------
# Sidebar animation settings
# ---------------------------------------------------------
SLIDE_MS = 500        # main panel sliding right to make room (slow = bigger)
SPROUT_MS = 150       # sidebar rising out of the background
SIDEBAR_WIDTH = 250   # width of the full sidebar card (icons + labels)
RAIL_WIDTH = 90       # width of the icons-only sidebar shown on hover
SIDEBAR_GAP = 20      # gap between the sidebar and the main panel

# Page transition: the old page fades out, the new one fades in while
# sliding up a little. Set PAGE_FADE_OUT_MS to 0 to switch instantly.
PAGE_FADE_OUT_MS = 110
PAGE_FADE_IN_MS = 240
PAGE_SLIDE = 0.015    # how far the new page slides (fraction of its height)
HOVER_OPEN_DELAY = 0.12   # seconds the mouse must rest on the logo to open
HOVER_CLOSE_DELAY = 0.40  # grace period before closing after the mouse leaves
HEADER_BUTTON_GAP = 12    # space between the theme switch and the help button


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


def flat_shadow():
  """Shadows that sit flat on the background (invisible). Animating from
  this to raised_shadow() makes a card look like it rises out of the page."""
  return [
      ft.BoxShadow(
          blur_radius=0,
          spread_radius=0,
          color=neo_ui.BASE,  # follows the current theme
          offset=ft.Offset(0, 0),
      )
      for _ in range(2)
  ]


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
TITLE_BAR_COLOR = "#EFE9E0"   # bar background (same as the page)
TITLE_BAR_TEXT = "#3A3430"    # title text
TITLE_BAR_BORDER = "#DED4C6"  # thin window outline
TITLE_BAR_DARK = False        # True if the bar is dark (makes the buttons white)

# For a maroon bar instead, use:
# TITLE_BAR_COLOR = "#821515"
# TITLE_BAR_TEXT = "#FAF7F2"
# TITLE_BAR_BORDER = "#821515"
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
_DARK_BAR = ("#1F1D1B", "#EDE6DC", "#1F1D1B", True)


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


def get_centered_position(width: int, height: int):
  if sys.platform != "win32":
    return None, None
  try:
    user32 = ctypes.windll.user32
    work = wintypes.RECT()
    user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(work), 0)
    try:
      scale = user32.GetDpiForSystem() / 96.0
    except Exception:
      scale = 1.0
    area_w = (work.right - work.left) / scale
    area_h = (work.bottom - work.top) / scale
    left = work.left / scale + (area_w - width) / 2
    top = work.top / scale + (area_h - height) / 2
    return max(int(left), 0), max(int(top), 0)
  except Exception:
    return None, None


def fine_tune_center_win32(title: str, timeout: float = 5.0):
  if sys.platform != "win32":
    return
  user32 = ctypes.windll.user32
  hwnd = 0
  deadline = time.time() + timeout
  while time.time() < deadline:
    hwnd = user32.FindWindowW(None, title)
    if hwnd:
      break
    time.sleep(0.1)
  if not hwnd:
    return

  set_window_icon(hwnd)
  style_title_bar(hwnd) 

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


# ---------------------------------------------------------
# Topics live in the topics/ folder (one file each). To change a page's
# title, buttons or logic, edit its file there. To add or remove a topic,
# edit the TOPICS list in topics/__init__.py.
# ---------------------------------------------------------
VIEW_CONFIG = {t.NAME: (t.ICON, t.CONFIG) for t in TOPICS}


def main(page: ft.Page):
  page.title = WINDOW_TITLE
  page.vertical_alignment = ft.MainAxisAlignment.CENTER
  page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
  page.bgcolor = BASE
  page.padding = ft.Padding.only(left=20, top=15, right=20, bottom=20)

  w_width = 1150
  w_height = 750
  page.window.width = w_width
  page.window.height = w_height
  page.window.resizable = True
  # The launch size is also the smallest the window can be dragged to,
  # so the layout never gets squeezed into an unusable size.
  page.window.min_width = w_width
  page.window.min_height = w_height

  left, top = get_centered_position(w_width, w_height)
  if left is not None:
    page.window.left = left
    page.window.top = top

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
      if isinstance(speed, (int, float)) and 1 <= speed <= 10:
        slider.value = speed

      def on_speed_done(e, s=slider):
        page_settings(view_name)["speed"] = s.value
        save_settings(settings)

      slider.on_change_end = on_speed_done

    lang_row = h.get("lang_row")
    if lang_row is not None:
      for chip in lang_row.controls:
        label = getattr(neo_ui.inner_content(chip), "value", None)

        def remember(e, original=chip.on_click, label=label):
          original(e)
          page_settings(view_name)["lang"] = label
          save_settings(settings)

        chip.on_click = remember
      wanted = saved.get("lang")
      for chip in lang_row.controls:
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
    match_theme([views[view_name]])
    if current["shown"]:
      restore_page(view_name)
    else:
      waiting_restore.append(view_name)  # done once the window is shown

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
    if current["shown"]:
      save_settings(settings)
    neo_ui.stop_typing()  # the text box on the old page no longer has focus
    if not current["shown"] or PAGE_FADE_OUT_MS <= 0:
      show_now(view_name)  # first page, before the window is shown
      if current["shown"]:
        page.update()
      return
    page.run_task(transition, view_name, current["token"])

  nav_col = ft.Column(spacing=12, expand=True)  # fills the sidebar's height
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

  # The sidebar card starts "flat": invisible, shadowless and slightly small.
  # Its width comes from the slot it sits in (slot width minus the gap).
  sidebar = neo_card(nav_col, padding=20)
  sidebar.opacity = 0
  sidebar.scale = 0.96
  sidebar.shadow = flat_shadow()
  sidebar.animate = ft.Animation(SPROUT_MS, ft.AnimationCurve.EASE_OUT)
  sidebar.animate_opacity = ft.Animation(SPROUT_MS, ft.AnimationCurve.EASE_OUT)
  sidebar.animate_scale = ft.Animation(SPROUT_MS, ft.AnimationCurve.EASE_OUT)

  # The slot starts at width 0. Growing it pushes the main panel to the right
  # (the main panel is set to expand, so it shrinks to make space).
  sidebar_slot = ft.Container(
      content=sidebar,
      width=0,
      padding=ft.Padding.only(right=SIDEBAR_GAP),
      animate=ft.Animation(SLIDE_MS, ft.AnimationCurve.EASE_IN_OUT),
  )

  main_panel = neo_card(content_area, padding=25, expand=True)

  # Landing page: shown first, and opened by the "Home" sidebar button.
  views["Home"] = build_home(VIEW_CONFIG, set_view)
  views["About"] = build_about()
  # Open the page you were on last time (Home on the first launch).
  start_view = settings.get("view")
  if start_view not in views and start_view not in topics_by_name:
    start_view = "Home"
  set_view(start_view)

  # Sidebar behavior:
  #   hover the logo  -> a slim sidebar with only icons appears
  #   click the logo  -> it expands to the full sidebar and stays open (pinned)
  #   click it again  -> it closes
  #   leave the logo  -> the slim sidebar closes (a pinned one stays)
  # Levels: CLOSED (hidden) < RAIL (icons only) < FULL (icons + labels)
  CLOSED, RAIL, FULL = 0, 1, 2
  sb = {
      "level": CLOSED,      # what is currently on screen
      "want": CLOSED,       # what we want to be on screen
      "running": False,     # an animation is in progress
      "pinned": False,      # opened by a click, so it ignores mouse-leave
      "over_logo": False,
      "over_sidebar": False,
      "suppress": False,    # ignore hover right after a click-to-close
      "token": 0,           # cancels pending open/close timers
  }

  # Labels start hidden because the sidebar starts out icons-only.
  # (Each icon gets a tooltip with its name while the labels are hidden.)
  for nav_name, nav_item in nav_items.items():
    label = neo_ui.inner_content(nav_item).controls[1]
    label.visible = False
    nav_item.tooltip = nav_name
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

  async def show_labels():
    for nav_name, nav_item in nav_items.items():
      label = neo_ui.inner_content(nav_item).controls[1]
      label.visible = True
      nav_item.tooltip = None
      try:
        label.opacity = 0
      except Exception:
        pass
    await step(0.03)
    for nav_item in nav_items.values():
      try:
        neo_ui.inner_content(nav_item).controls[1].opacity = 1
      except Exception:
        pass
    await step(0.18)

  async def hide_labels():
    for nav_item in nav_items.values():
      try:
        neo_ui.inner_content(nav_item).controls[1].opacity = 0
      except Exception:
        pass
    await step(0.18)
    for nav_name, nav_item in nav_items.items():
      neo_ui.inner_content(nav_item).controls[1].visible = False
      nav_item.tooltip = nav_name
    await step(0)

  async def flatten_and_close():
    sidebar.opacity = 0
    sidebar.scale = 0.96
    sidebar.shadow = flat_shadow()
    await step(SPROUT_MS / 1000)
    sidebar_slot.width = 0
    await step(SLIDE_MS / 1000)

  async def sync_sidebar():
    """Moves one level at a time until the sidebar matches sb["want"]. If the
    wish changes mid-animation, the loop picks it up when the step finishes."""
    if sb["running"]:
      return
    sb["running"] = True
    try:
      while sb["level"] != sb["want"]:
        level, want = sb["level"], sb["want"]
        if want > level:
          if level == CLOSED:
            # closed -> icons only: panel slides, then the sidebar sprouts
            sidebar_slot.width = RAIL_WIDTH + SIDEBAR_GAP
            await step(SLIDE_MS / 1000)
            sidebar.opacity = 1
            sidebar.scale = 1
            sidebar.shadow = raised_shadow(6, 12)
            await step(SPROUT_MS / 1000)
            sb["level"] = RAIL
          else:
            # icons only -> full: sidebar widens, then labels fade in
            sidebar_slot.width = SIDEBAR_WIDTH + SIDEBAR_GAP
            await step(SLIDE_MS / 1000)
            await show_labels()
            sb["level"] = FULL
        else:
          if level == FULL:
            await hide_labels()
            if want == CLOSED:
              await flatten_and_close()
              sb["level"] = CLOSED
            else:
              sidebar_slot.width = RAIL_WIDTH + SIDEBAR_GAP
              await step(SLIDE_MS / 1000)
              sb["level"] = RAIL
          else:
            await flatten_and_close()
            sb["level"] = CLOSED
    finally:
      sb["running"] = False

  def is_hovering():
    return sb["over_logo"] or sb["over_sidebar"]

  async def open_after_delay():
    sb["token"] += 1
    token = sb["token"]
    await asyncio.sleep(HOVER_OPEN_DELAY)
    if token == sb["token"] and is_hovering() and not sb["suppress"]:
      if sb["want"] == CLOSED:  # never shrink a pinned, full sidebar
        sb["want"] = RAIL
      await sync_sidebar()

  async def close_after_delay():
    sb["token"] += 1
    token = sb["token"]
    await asyncio.sleep(HOVER_CLOSE_DELAY)
    if token == sb["token"] and not is_hovering() and not sb["pinned"]:
      sb["want"] = CLOSED
      await sync_sidebar()

  async def on_logo_hover(e):
    sb["over_logo"] = _is_hover(e)
    if sb["over_logo"]:
      await open_after_delay()
    else:
      sb["suppress"] = False
      await close_after_delay()

  async def on_sidebar_hover(e):
    # Staying over the sidebar keeps it open, so you can reach its buttons.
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
      sb["want"] = CLOSED
    else:
      sb["pinned"] = True
      sb["want"] = FULL
    await sync_sidebar()

  sidebar_slot.on_hover = on_sidebar_hover

  # Use default logo if one is found; otherwise fall back to a menu icon.
  logo_file = find_logo_file()
  if logo_file:
    logo = ft.Image(src=logo_file, width=64, height=64)
  else:
    logo = ft.Icon(ft.Icons.MENU_ROUNDED, color="#FAF7F2", size=26)

  header, logo_btn = neo_header(
      "AlgoLens",   # wordmark next to the logo
      "",
      logo,
      on_logo_click,
  )
  logo_btn.on_hover = on_logo_hover
  logo_btn.tooltip = "Hover to peek at the menu, click to open it"

  # Dark mode switch on the right side of the header.
  def on_theme_toggle(dark):
    apply_theme(
        "dark" if dark else "light",
        page,
        [root, help_overlay] + list(views.values()),
    )
    set_title_bar_theme(dark)
    settings["dark"] = dark
    save_settings(settings)
    if LOGO_FILE_DARK and logo_file and isinstance(logo, ft.Image):
      logo.src = LOGO_FILE_DARK if dark else logo_file
      logo.update()

  theme_switch, set_theme_switch = build_theme_switch(on_theme_toggle)

  # Help card (opened by the ? button, the ? key or F1).
  help_overlay, show_help, hide_help, help_open = build_help_overlay()

  async def on_help_click(e):
    await show_help()

  help_button = neo_icon_button(
      getattr(ft.Icons, "QUESTION_MARK_ROUNDED", ft.Icons.HELP_OUTLINE),
      "Help & shortcuts  (?)", on_click=on_help_click, size=36,
  )
  # Right side of the header: theme switch, then help (HEADER_BUTTON_GAP
  # apart).
  header.content.controls.append(ft.Container(expand=True))
  header.content.controls.append(ft.Row(
      [theme_switch, help_button],
      spacing=HEADER_BUTTON_GAP,
      tight=True,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  ))

  root = ft.Column(
      [
          header,
          ft.Row(
              [sidebar_slot, main_panel],
              expand=True,
              spacing=0,  # the gap now lives inside the slot
              vertical_alignment=ft.CrossAxisAlignment.STRETCH,
          ),
      ],
      expand=True,
      spacing=20,
      horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
  )
  page.overlay.append(help_overlay)
  page.add(root)
  current["shown"] = True

  # Saved settings that need the window on screen.
  if settings.get("dark"):
    set_theme_switch(True)
    on_theme_toggle(True)
  for view_name in waiting_restore:
    restore_page(view_name)
  waiting_restore.clear()
  page.update()

  # Keyboard shortcuts for the topic pages (ignored while typing in a box):
  #   Space        play / pause
  #   Right arrow  one step
  #   R            reset
  #   ? or F1      help card      Esc  close it
  async def on_key(e):
    key = getattr(e, "key", "") or ""
    name = "space" if key == " " else key.replace(" ", "").lower()
    if help_open():
      if name in ("escape", "f1", "?") or (name == "/" and getattr(e, "shift", False)):
        await hide_help()
      return  # the app behind the help card ignores keys
    if name == "f1":
      await show_help()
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
    elif name == "r":
      button = playback["reset"]
    else:
      return
    result = button.on_click(e)
    if asyncio.iscoroutine(result):
      await result

  page.on_keyboard_event = on_key

  # Window was launched hidden: center it, then reveal it.
  def center_then_show():
    try:
      fine_tune_center_win32(WINDOW_TITLE)
    finally:
      page.window.visible = True
      page.update()

  threading.Thread(target=center_then_show, daemon=True).start()


if __name__ == "__main__":
  ft.run(main, view=ft.AppView.FLET_APP_HIDDEN, assets_dir=ASSETS_DIR)