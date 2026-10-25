"""The About page (app info + team credits) and the Help card.

Usage (in main.py):
    from about_page import build_about, build_help_overlay
    views["About"] = build_about()
    sections = build_about_sections()   # the same content, e.g. for Home
    overlay, show_help, hide_help, help_open = build_help_overlay()

To change the team list, edit TEAM below (keep it in sync with README.md).
"""

import asyncio

import flet as ft

import neo_ui
from neo_ui import (DIVIDER, TEXT_MUTED, TEXT_PRIMARY, icon_well, neo_card,
                    neo_icon_button)

APP_NAME = "AlgoLens"
APP_VERSION = "1.0"
APP_TAGLINE = "Data Structures & Algorithms Visualizer"
APP_ABOUT = (
    "AlgoLens shows how data structures and algorithms work, one step at a "
    "time. Each step is drawn on screen while the matching line of code "
    "lights up beside it, in Pseudocode, C, C++, Java or Python."
)
COURSE = "DSA Final Project"
BUILT_WITH = "Python  ·  Flet"

CARD_ICON_COLOR = "#801414"  # same as the Home cards (dark mode recolors it)
SHADOW_ROOM = 22  # space around the cards so their shadows aren't cut off


def _icon(name, fallback="CIRCLE"):
  return getattr(ft.Icons, name, getattr(ft.Icons, fallback))


# (group title, icon name, [(name, role), ...])
TEAM = [
    ("Frontend", "PALETTE_ROUNDED", [
        ("Dave John Ferras",
         "Lead Frontend Developer · UI/UX Design & Integration"),
        ("Vensiel Rabaya",
         "Frontend Developer · Brand Identity & Splash Screen Design"),
        ("Dyanna Rose Laurencio",
         "Frontend Developer · Brand Identity & Splash Screen Design"),
    ]),
    ("Backend", "MEMORY_ROUNDED", [
        ("Alexa Thea Delana",
         "Backend Developer · Linear Data Structures (Linked List & Stacks)"),
        ("Ralph Vincent Fuerzas",
         "Backend Developer · Graph & Tree Algorithms (Dijkstra's & Traversals)"),
        ("Eleija Ganal",
         "Backend Developer · Sorting Algorithms & Queue Operations"),
    ]),
    ("Documentation", "DESCRIPTION_ROUNDED", [
        ("Josh Nolasco", "Technical Writer · Project Documentation"),
        ("Missie Tulo", "Technical Writer · Project Documentation"),
    ]),
    ("QA / QC / Testing", "VERIFIED_ROUNDED", [
        ("Rud Christian Tiu",
         "QA / QC Tester · Functional Testing & Quality Control"),
        ("Aron Jorda", "QA / QC Tester · Functional Testing & Quality Control"),
        ("Drew Justin Bantan",
         "QA / QC Tester · Functional Testing & Quality Control"),
    ]),
]

# Shown in the Help card: (keys, what they do)
SHORTCUTS = [
    ("Space", "Play / pause"),
    ("→", "Next step"),
    ("←", "Step back (where the ◀ button shows)"),
    ("R", "Reset"),
    ("Enter", "Run the main action of a text box (Push, Insert, Create…)"),
    ("?  or  F1", "Open this help"),
    ("Esc", "Close this help"),
]
TIPS = [
    ("MENU_ROUNDED",
     "Hover the logo to peek at the menu; click it to keep the menu open."),
    ("SWAP_HORIZ_ROUNDED",
     "Drag the line between the drawing and the code to resize the code box; "
     "double-click it to reset."),
    ("SPEED_ROUNDED", "The Speed slider changes how fast steps play."),
    ("DARK_MODE_ROUNDED", "The switch at the top right turns dark mode on/off."),
    ("SAVE_ROUNDED",
     "AlgoLens remembers your theme, last page, speed and code language."),
]


# ---------------------------------------------------------
# About page
# ---------------------------------------------------------
def _member_row(name, role):
  return ft.Column(
      [
          ft.Text(name, size=14, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
          ft.Text(role, size=12, color=TEXT_MUTED),
      ],
      spacing=1,
      tight=True,
  )


def _team_card(title, icon, members):
  return neo_card(
      ft.Column(
          [
              ft.Row(
                  [
                      icon_well(_icon(icon), CARD_ICON_COLOR, size=40,
                                icon_size=20),
                      ft.Text(title, size=16, weight=ft.FontWeight.BOLD,
                              color=TEXT_PRIMARY),
                  ],
                  spacing=12,
              ),
              ft.Divider(height=8, color=DIVIDER),
          ]
          + [_member_row(n, r) for n, r in members],
          spacing=10,
          tight=True,
      ),
      padding=20,
      radius=18,
      expand=True,
  )


def build_about_sections():
  """The About content (description card, "The Team" title, team cards) as
  a list of controls. Used by the About page and the bottom of Home; each
  call builds new controls, so both pages can show it."""
  info = neo_card(
      ft.Column(
          [
              ft.Text(APP_ABOUT, size=14, color=TEXT_PRIMARY),
              ft.Row(
                  [
                      ft.Icon(_icon("SCHOOL_ROUNDED"), size=18,
                              color=CARD_ICON_COLOR),
                      ft.Text(COURSE, size=13, color=TEXT_MUTED),
                      ft.Container(width=16),
                      ft.Icon(_icon("CODE_ROUNDED"), size=18,
                              color=CARD_ICON_COLOR),
                      ft.Text(f"Built with {BUILT_WITH}", size=13,
                              color=TEXT_MUTED),
                  ],
                  spacing=6,
                  wrap=True,
              ),
          ],
          spacing=12,
          tight=True,
      ),
      padding=20,
      radius=18,
  )
  # Two team cards per row, same width.
  cards = [_team_card(*group) for group in TEAM]
  rows = [
      ft.Row(cards[i:i + 2], spacing=24,
             vertical_alignment=ft.CrossAxisAlignment.START)
      for i in range(0, len(cards), 2)
  ]
  return [
      info,
      ft.Text("The Team", size=18, weight=ft.FontWeight.BOLD,
              color=TEXT_PRIMARY),
      ft.Column(rows, spacing=24),
  ]


def build_about():
  """The About page: what the app is, and who made it."""
  header = ft.Column(
      [
          ft.Text(f"About {APP_NAME}", size=28, weight=ft.FontWeight.BOLD,
                  color=TEXT_PRIMARY),
          ft.Text(f"{APP_TAGLINE}  ·  version {APP_VERSION}", size=14,
                  color=TEXT_MUTED),
      ],
      spacing=4,
  )
  # The title stays put; only the part below it scrolls. Both get the same
  # side padding (SHADOW_ROOM) so the cards' soft shadows fit inside the
  # scroll area instead of being cut off at its edges.
  fixed_top = ft.Container(
      content=ft.Column(
          [header, ft.Divider(height=10, color=DIVIDER)],
          spacing=12,
      ),
      padding=ft.Padding.only(left=SHADOW_ROOM, right=SHADOW_ROOM),
  )
  scrolling_part = ft.Column(
      [
          ft.Container(
              content=ft.Column(
                  build_about_sections(),
                  spacing=18,
                  horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
              ),
              padding=ft.Padding.only(left=SHADOW_ROOM, right=SHADOW_ROOM,
                                      top=SHADOW_ROOM, bottom=SHADOW_ROOM + 8),
          ),
      ],
      expand=True,
      scroll=ft.ScrollMode.AUTO,
  )
  return ft.Column([fixed_top, scrolling_part], spacing=0, expand=True)


# ---------------------------------------------------------
# Help card (shown over the whole window)
# ---------------------------------------------------------
SCRIM = "#66000000"   # dims the app behind the card (#AARRGGBB, 66 = 40%)
FADE_MS = 160


def _key_cap(text):
  """A small pressed-in box that looks like a keyboard key."""
  box = ft.Container(
      content=ft.Text(text, size=12, weight=ft.FontWeight.BOLD,
                      color=neo_ui.PRESSED_TEXT, no_wrap=True),
      padding=ft.Padding.symmetric(horizontal=10, vertical=4),
      border_radius=8,
  )
  neo_ui.make_inset(box)
  return box


def build_help_overlay():
  """Returns (overlay, show, hide, is_open). Add `overlay` to page.overlay;
  `await show()` / `await hide()` open or close it."""
  state = {"open": False}

  def shortcut_row(keys, action):
    return ft.Row(
        [
            ft.Container(content=_key_cap(keys), width=110,
                         alignment=ft.Alignment(-1, 0)),
            ft.Text(action, size=13, color=TEXT_PRIMARY, expand=True),
        ],
        spacing=12,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

  def tip_row(icon, text):
    return ft.Row(
        [
            ft.Icon(_icon(icon), size=18, color=CARD_ICON_COLOR),
            ft.Text(text, size=13, color=TEXT_PRIMARY, expand=True),
        ],
        spacing=12,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )

  def section(title):
    return ft.Text(title, size=13, weight=ft.FontWeight.BOLD,
                   color=TEXT_MUTED)

  close_btn = neo_icon_button(_icon("CLOSE_ROUNDED"), "Close  (Esc)", size=36)

  card = neo_card(
      ft.Column(
          [
              ft.Row(
                  [
                      ft.Column(
                          [
                              ft.Text("Help & shortcuts", size=20,
                                      weight=ft.FontWeight.BOLD,
                                      color=TEXT_PRIMARY),
                              ft.Text(f"{APP_NAME} {APP_VERSION}", size=12,
                                      color=TEXT_MUTED),
                          ],
                          spacing=0,
                          tight=True,
                          expand=True,
                      ),
                      close_btn,
                  ],
                  vertical_alignment=ft.CrossAxisAlignment.START,
              ),
              ft.Divider(height=8, color=DIVIDER),
              section("KEYBOARD  (on the topic pages; not while typing)"),
              ft.Column([shortcut_row(k, a) for k, a in SHORTCUTS],
                        spacing=8, tight=True),
              ft.Divider(height=8, color=DIVIDER),
              section("TIPS"),
              ft.Column([tip_row(i, t) for i, t in TIPS], spacing=10,
                        tight=True),
          ],
          spacing=12,
          tight=True,
          scroll=ft.ScrollMode.AUTO,
      ),
      padding=26,
      radius=22,
      width=560,
  )
  card.on_click = lambda e: None  # clicks on the card don't close it

  overlay = ft.Container(
      content=card,
      alignment=ft.Alignment(0, 0),
      bgcolor=SCRIM,
      padding=40,
      left=0, top=0, right=0, bottom=0,
      visible=False,
      opacity=0,
      animate_opacity=ft.Animation(FADE_MS, ft.AnimationCurve.EASE_OUT),
  )

  def safe_update():
    try:
      overlay.update()
    except Exception:
      pass

  async def show():
    if state["open"]:
      return
    state["open"] = True
    overlay.visible = True
    safe_update()
    await asyncio.sleep(0.02)
    overlay.opacity = 1
    safe_update()

  async def hide():
    if not state["open"]:
      return
    state["open"] = False
    overlay.opacity = 0
    safe_update()
    await asyncio.sleep(FADE_MS / 1000)
    if not state["open"]:
      overlay.visible = False
      safe_update()

  async def on_close(e):
    await hide()

  overlay.on_click = on_close   # clicking the dimmed area closes it
  close_btn.on_click = on_close
  return overlay, show, hide, lambda: state["open"]
