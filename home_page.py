"""Landing page for AlgoLens (design: "Home 1 · Hero + topics").

Layout:
    [ quick-start panel ] [ hero banner                          ]
    [  Home               ] [ Topics · 6 topics                    ]
    [  Continue card      ] [ topic card | topic card | topic card ]
    [  Shortcuts          ] [ topic card | topic card | topic card ]
    [  About & team       ]

The right side has two "screens" that snap: the hero + topics, and the
About content below it. Scrolling down glides to About; scrolling up at
the top of About snaps back. The panel's About & team link does the same.

Usage (in main.py):
    from home_page import build_home
    views["Home"], refresh_home = build_home(
        VIEW_CONFIG, set_view, on_help=..., get_recent=...)
    refresh_home()   # call before showing Home (updates the Continue card)
"""

import time

import flet as ft

import neo_ui
from about_page import SHADOW_ROOM, build_about_sections

from neo_ui import (
    hand_cursor,
    icon_well,
    make_inset,
    TEXT_MUTED,
    TEXT_PRIMARY,
    _is_hover,
    neo_card,
    raised_shadow,
)

CARD_ICON_COLOR = "#801414"
CARD_COLUMNS = 3     # topic cards per row; they stretch to fill the space
PANEL_WIDTH = 248    # the quick-start panel on the left
# Topic card sizes (the cards stretch to fill the screen, so these keep
# them from looking empty).
CARD_WELL_SIZE = 64      # the icon circle
CARD_TITLE_SIZE = 20     # "Sorting"
CARD_TAG_SIZE = 12.5     # "7 algorithms"
CARD_BLURB_SIZE = 14     # the description

# Hero banner colors. HERO_COLOR follows the theme (it is the accent color);
# the cream text stays the same in both themes.
HERO_COLOR = "#801414"
HERO_TEXT = "#FAF4EC"
HERO_SUBTEXT = "#EBDDD3"
HERO_BUTTON_INK = "#811414"   # maroon on the cream button, both themes
                              # (not #801414, which dark mode turns light red)
HERO_PANEL = "#29000000"      # the darker box behind the little bar chart
HERO_BARS = [40, 65, 30, 85, 55, 100, 45, 75, 60]   # % heights
HERO_BAR_HIGHLIGHT = (3, 4)   # these two are "being compared"

# The snap between the two screens.
SNAP_MS = 520
SNAP_CURVE = ft.AnimationCurve.EASE_OUT_CUBIC
SNAP_COOLDOWN = 0.7

# Tag and short description on each topic card. A topic missing here falls
# back to its subtitle from VIEW_CONFIG.
TOPIC_INFO = {
    "Sorting": ("7 algorithms", "Bubble, selection, insertion, merge, counting, radix and quick sort, step by step."),
    "Linked List": ("3 types", "Singly, doubly and circular lists: insert, delete and search."),
    "Stacks": ("LIFO", "Push, pop and peek on a stack of up to 8 items."),
    "Queues": ("FIFO", "Enqueue, dequeue and peek with an adjustable capacity."),
    "Trees": ("3 traversals", "Build a binary search tree, then walk it pre-, in- or post-order."),
    "Graphs": ("3 algorithms", "Dijkstra's shortest paths, plus Prim's and Kruskal's minimum spanning trees."),
}

SHORTCUTS = [("Space", "Play / pause"), ("→", "Next step"), ("R", "Reset"),
             ("?", "Help")]


def _icon(name, fallback="CIRCLE"):
  return getattr(ft.Icons, name, getattr(ft.Icons, fallback))


def _wheel_dy(e):
  """Up/down movement of a mouse-wheel event (> 0 = scrolling down)."""
  delta = getattr(e, "scroll_delta", None)
  if delta is not None and getattr(delta, "y", None) is not None:
    return delta.y
  for name in ("scroll_delta_y", "delta_y"):
    value = getattr(e, name, None)
    if isinstance(value, (int, float)):
      return value
  return 0


def _link(text, icon_name, on_click, icon_first=False):
  """A small text button like "About & team"."""
  icon = ft.Icon(_icon(icon_name), size=18, color=TEXT_MUTED)
  label = ft.Text(text, size=13, weight=ft.FontWeight.W_500, color=TEXT_MUTED)
  link = ft.Container(
      content=ft.Row([icon, label] if icon_first else [label, icon],
                     spacing=6, tight=True),
      padding=ft.Padding.symmetric(horizontal=12, vertical=6),
      border_radius=14,
      on_click=on_click,
  )
  return hand_cursor(link)


def _section_label(text):
  return ft.Container(
      content=ft.Text(text, size=11.5, weight=ft.FontWeight.W_700,
                      color=TEXT_MUTED),
      padding=ft.Padding.only(left=10, top=14, bottom=4),
  )


def _with_hover(card, rest=(6, 12), lifted=(8, 16)):
  def on_hover(e):
    e.control.shadow = raised_shadow(*(lifted if _is_hover(e) else rest))
    e.control.update()
  card.on_hover = on_hover
  return card


def build_home(view_config, open_view, on_help=None, get_recent=None):
  """view_config: the VIEW_CONFIG dict. open_view: function taking a page
  name (the sidebar's set_view). on_help(): opens the help card.
  get_recent(): (topic name, detail text) of the last topic used, or None.
  Returns (view, refresh); call refresh() before showing Home."""

  state = {"at": "topics", "about_top": True, "last_snap": 0.0}

  # ================================================== quick-start panel
  continue_icon = ft.Container()
  continue_name = ft.Text("", size=14, weight=ft.FontWeight.BOLD,
                          color=TEXT_PRIMARY, no_wrap=True)
  continue_detail = ft.Text("", size=12, color=TEXT_MUTED, no_wrap=True,
                            overflow=ft.TextOverflow.ELLIPSIS)
  continue_target = {"name": "Sorting"}

  continue_card = neo_card(
      ft.Row(
          [
              continue_icon,
              ft.Column([continue_name, continue_detail], spacing=1,
                        tight=True, expand=True),
              ft.Icon(_icon("CHEVRON_RIGHT_ROUNDED"), size=18,
                      color=TEXT_MUTED),
          ],
          spacing=12,
          vertical_alignment=ft.CrossAxisAlignment.CENTER,
      ),
      padding=12,
      radius=14,
      ink=True,
      on_click=lambda e: open_view(continue_target["name"]),
      tooltip="Pick up where you left off",
  )
  continue_card.shadow = raised_shadow(4, 8)
  _with_hover(continue_card, rest=(4, 8), lifted=(6, 12))
  neo_ui.add_press_effect(continue_card, lambda: raised_shadow(4, 8),
                          lambda: raised_shadow(6, 12))
  hand_cursor(continue_card)

  def refresh():
    """Show the last topic used (or Sorting on the first launch)."""
    recent = get_recent() if get_recent else None
    if recent and recent[0] in view_config:
      name, detail = recent
    else:
      name, detail = "Sorting", "Not opened yet: start here"
    continue_target["name"] = name
    continue_name.value = name
    continue_detail.value = detail or "Open it again"
    continue_icon.content = icon_well(view_config[name][0], CARD_ICON_COLOR,
                                      size=38, icon_size=18)

  def key_row(key, does):
    cap = ft.Container(
        content=ft.Text(key, size=12, weight=ft.FontWeight.BOLD,
                        color=neo_ui.PRESSED_TEXT, no_wrap=True),
        width=58,
        padding=ft.Padding.symmetric(vertical=4),
        border_radius=8,
        alignment=ft.Alignment(0, 0),
    )
    make_inset(cap)
    return ft.Container(
        content=ft.Row([cap, ft.Text(does, size=13, color=TEXT_PRIMARY)],
                       spacing=10,
                       vertical_alignment=ft.CrossAxisAlignment.CENTER),
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
    )

  panel = neo_card(
      ft.Column(
          [
              ft.Container(
                  content=ft.Column(
                      [
                          ft.Text("Home", size=20, weight=ft.FontWeight.BOLD,
                                  color=TEXT_PRIMARY),
                          ft.Text("Welcome to AlgoLens", size=12.5,
                                  color=TEXT_MUTED),
                      ],
                      spacing=2,
                  ),
                  padding=ft.Padding.only(left=8, bottom=4),
              ),
              _section_label("CONTINUE"),
              continue_card,
              _section_label("SHORTCUTS"),
          ]
          + [key_row(k, d) for k, d in SHORTCUTS]
          + [
              ft.Container(expand=True),
              _link("About & team", "GROUPS_ROUNDED", lambda e: go("about"),
                    icon_first=True),
          ],
          spacing=6,
          expand=True,
      ),
      padding=ft.Padding.symmetric(horizontal=16, vertical=22),
      radius=24,
      width=PANEL_WIDTH,
  )

  # ================================================== hero banner
  def hero_button(text, on_click, primary):
    if primary:
      content = ft.Row(
          [ft.Icon(_icon("PLAY_ARROW_ROUNDED"), size=18,
                   color=HERO_BUTTON_INK),
           ft.Text(text, size=14, weight=ft.FontWeight.BOLD,
                   color=HERO_BUTTON_INK)],
          spacing=6, tight=True)
    else:
      content = ft.Text(text, size=14, weight=ft.FontWeight.W_600,
                        color=HERO_TEXT)
    # No fixed height/alignment here: in a Row those make a Container
    # stretch to the full width. The padding sizes it to its label instead.
    button = ft.Container(
        content=content,
        padding=ft.Padding.symmetric(horizontal=20, vertical=11),
        border_radius=21,
        bgcolor=HERO_TEXT if primary else None,
        border=None if primary else ft.Border.all(1.5, "#99FAF4EC"),
        ink=True,
        on_click=on_click,
    )
    neo_ui.add_press_effect(button)
    return hand_cursor(button)

  def on_help_click(e):
    if on_help:
      on_help()

  hero_chart = ft.Container(
      content=ft.Row(
          [
              ft.Container(
                  expand=True,
                  height=round(98 * h / 100),
                  border_radius=ft.BorderRadius.only(
                      top_left=6, top_right=6, bottom_left=3, bottom_right=3),
                  bgcolor="#F2C879" if i in HERO_BAR_HIGHLIGHT else "#D1FAF4EC",
              )
              for i, h in enumerate(HERO_BARS)
          ],
          spacing=6,
          vertical_alignment=ft.CrossAxisAlignment.END,
      ),
      width=220,
      height=130,
      padding=16,
      border_radius=18,
      bgcolor=HERO_PANEL,
  )

  hero = ft.Container(
      content=ft.Row(
          [
              ft.Column(
                  [
                      ft.Text("DATA STRUCTURES & ALGORITHMS VISUALIZER",
                              size=12, weight=ft.FontWeight.W_600,
                              color=HERO_SUBTEXT),
                      ft.Text("Watch every step. Read every line.", size=30,
                              weight=ft.FontWeight.BOLD, color=HERO_TEXT),
                      ft.Text(
                          "Each step is drawn on screen while the matching "
                          "line of code lights up beside it, in Pseudocode, "
                          "C, C++, Java or Python.",
                          size=14, color=HERO_SUBTEXT, max_lines=2,
                          overflow=ft.TextOverflow.ELLIPSIS),
                      ft.Container(height=4),
                      ft.Row(
                          [
                              hero_button("Start with Sorting",
                                          lambda e: open_view("Sorting"),
                                          primary=True),
                              hero_button("Shortcuts (?)", on_help_click,
                                          primary=False),
                          ],
                          spacing=12,
                          wrap=True,
                      ),
                  ],
                  spacing=8,
                  expand=True,
              ),
              hero_chart,
          ],
          spacing=24,
          vertical_alignment=ft.CrossAxisAlignment.CENTER,
      ),
      padding=ft.Padding.symmetric(horizontal=30, vertical=26),
      border_radius=26,
      bgcolor=HERO_COLOR,
      shadow=raised_shadow(7, 16),
  )

  # ================================================== topic cards
  def topic_card(name, icon, tag, blurb):
    tag_box = ft.Container(
        content=ft.Text(tag, size=CARD_TAG_SIZE, weight=ft.FontWeight.W_600,
                        color=TEXT_MUTED, no_wrap=True),
        padding=ft.Padding.symmetric(horizontal=10, vertical=3),
        border_radius=13,
        border=ft.Border.all(1, neo_ui.INSET_BORDER),
    )
    card = neo_card(
        ft.Row(
            [
                icon_well(icon, CARD_ICON_COLOR, size=CARD_WELL_SIZE,
                          icon_size=round(CARD_WELL_SIZE * 0.47)),
                ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Text(name, size=CARD_TITLE_SIZE,
                                        weight=ft.FontWeight.BOLD,
                                        color=TEXT_PRIMARY, no_wrap=True),
                                tag_box,
                            ],
                            spacing=10,
                            wrap=True,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        ft.Text(blurb, size=CARD_BLURB_SIZE, color=TEXT_MUTED,
                                max_lines=3,
                                overflow=ft.TextOverflow.ELLIPSIS),
                    ],
                    spacing=6,
                    tight=True,
                    expand=True,
                ),
            ],
            spacing=18,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding.symmetric(horizontal=22, vertical=16),
        radius=18,
        expand=True,   # width: shares the row; height: fills the row
        ink=True,
        on_click=lambda e: open_view(name),
    )
    return hand_cursor(_with_hover(card))

  cards = []
  for name, (icon, kwargs) in view_config.items():
    tag, blurb = TOPIC_INFO.get(name, ("", kwargs.get("subtitle", "")))
    cards.append(topic_card(name, icon, tag, blurb))

  rows = []
  for i in range(0, len(cards), CARD_COLUMNS):
    row_cards = cards[i:i + CARD_COLUMNS]
    while len(row_cards) < CARD_COLUMNS:
      row_cards.append(ft.Container(expand=True))  # keeps widths equal
    rows.append(ft.Row(row_cards, spacing=22, expand=True,
                       vertical_alignment=ft.CrossAxisAlignment.STRETCH))

  topics_heading = ft.Row(
      [
          ft.Text("Topics", size=20, weight=ft.FontWeight.BOLD,
                  color=TEXT_PRIMARY),
          ft.Text(f"{len(cards)} topics · pick one to start", size=13,
                  color=TEXT_MUTED),
      ],
      spacing=12,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  )

  # ================================================== the two screens
  topics_screen = ft.Container(
      content=ft.Column(
          [hero, topics_heading, ft.Column(rows, spacing=22, expand=True)],
          spacing=18,
          expand=True,
          horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
      ),
      padding=ft.Padding.only(left=SHADOW_ROOM, right=SHADOW_ROOM,
                              top=SHADOW_ROOM - 8, bottom=SHADOW_ROOM),
  )

  to_topics = _link("Back to topics", "KEYBOARD_ARROW_UP_ROUNDED",
                    lambda e: go("topics"), icon_first=True)

  def on_about_scroll(e):
    pixels = getattr(e, "pixels", None)
    if isinstance(pixels, (int, float)):
      state["about_top"] = pixels <= 1

  about_scroll = ft.Column(
      [
          ft.Container(
              content=ft.Column(
                  [
                      ft.Row([to_topics],
                             alignment=ft.MainAxisAlignment.CENTER),
                      ft.Text("About AlgoLens", size=18,
                              weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                  ]
                  + build_about_sections(),
                  spacing=18,
                  horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
              ),
              padding=ft.Padding.only(left=SHADOW_ROOM, right=SHADOW_ROOM,
                                      top=6, bottom=SHADOW_ROOM + 8),
          ),
      ],
      expand=True,
      scroll=ft.ScrollMode.AUTO,
      on_scroll=on_about_scroll,
  )

  def layer(content, y, opacity):
    return ft.Container(
        content=content,
        left=0, top=0, right=0, bottom=0,
        offset=ft.Offset(0, y),
        opacity=opacity,
        animate_offset=ft.Animation(SNAP_MS, SNAP_CURVE),
        animate_opacity=ft.Animation(SNAP_MS, SNAP_CURVE),
    )

  topics_layer = layer(topics_screen, 0, 1)
  about_layer = layer(about_scroll, 1, 0)

  def go(where):
    if where == state["at"]:
      return
    state["at"] = where
    state["last_snap"] = time.monotonic()
    showing_about = where == "about"
    topics_layer.offset = ft.Offset(0, -1 if showing_about else 0)
    topics_layer.opacity = 0 if showing_about else 1
    about_layer.offset = ft.Offset(0, 0 if showing_about else 1)
    about_layer.opacity = 1 if showing_about else 0
    if not showing_about:
      state["about_top"] = True
      try:
        neo_ui._run_quietly(about_scroll.scroll_to(offset=0, duration=0))
      except Exception:
        pass
    neo_ui._safe_update(screens)

  def on_wheel(e):
    if time.monotonic() - state["last_snap"] < SNAP_COOLDOWN:
      return
    dy = _wheel_dy(e)
    if state["at"] == "topics" and dy > 0:
      go("about")
    elif state["at"] == "about" and dy < 0 and state["about_top"]:
      go("topics")

  screens = ft.Container(
      content=ft.Stack([topics_layer, about_layer], expand=True),
      expand=True,
      clip_behavior=ft.ClipBehavior.HARD_EDGE,  # hide the waiting screen
  )
  wheel_area = ft.GestureDetector(
      content=screens,
      on_scroll=on_wheel,
      expand=True,
  )

  refresh()
  view = ft.Row(
      [panel, wheel_area],
      spacing=8,
      expand=True,
      vertical_alignment=ft.CrossAxisAlignment.STRETCH,
  )
  return view, refresh