"""Landing page for AlgoLens (design: "Home 1 · Hero + topics").

Layout:
    [ quick-start panel ] [ hero banner                          ]
    [  Home               ] [ Topics · 7 topics                    ]
    [  Continue card      ] [ topic card | topic card | topic card | ... ]
    [  Shortcuts          ] [ topic card | topic card | topic card       ]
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
import palette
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

CARD_ICON_COLOR = palette.LIGHT["CARD_ICON"]   # dark mode brightens it
CARD_COLUMNS = 4     # topic cards per row; they stretch to fill the space
PANEL_WIDTH = 248    # the quick-start panel on the left
# Topic card sizes (the cards stretch to fill the screen, so these keep
# them from looking empty).
CARD_WELL_SIZE = 52      # the icon circle
CARD_TITLE_SIZE = 20     # "Sorting"
CARD_TAG_SIZE = 12.5     # "7 algorithms"
CARD_BLURB_SIZE = 14     # the description
# Below this page width (the window minus its frame), Home uses its compact
# layout: the cards are too narrow there for the big icon beside the text.
COMPACT_BELOW = 1320
COMPACT_WELL_SIZE = 34
COMPACT_TITLE_SIZE = 16
COMPACT_HEADLINE_SIZE = 25

# Hero banner colors: the same in both themes (see palette.py).
HERO_COLOR = palette.MAROON
HERO_TEXT = palette.CREAM_ON_MAROON
HERO_SUBTEXT = "#EBDDD3"
HERO_BUTTON_INK = palette.MAROON_FIXED   # maroon on the cream button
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
    "Arrays": ("The basics", "Access, update, insert, delete and search in a fixed-size array."),
    "Sorting": ("7 algorithms", "Bubble, selection, insertion, merge, counting, radix and quick sort, step by step."),
    "Linked List": ("3 types", "Singly, doubly and circular lists: traverse, insert, delete and search."),
    "Stacks": ("LIFO", "Push, pop and peek, on an array or a linked list."),
    "Queues": ("FIFO", "Enqueue, dequeue and peek, on an array or a linked list."),
    "Trees": ("2 kinds", "Binary trees and BSTs: insert, delete, search, min / max, height and 4 traversals."),
    "Graphs": ("5 algorithms", "BFS, DFS, Dijkstra's, Prim's and Kruskal's, on graphs you can generate and edit."),
}

FIRST_TOPIC = "Arrays"   # where a new user starts (the Home buttons)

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


def build_home(view_config, open_view, on_help=None, get_recent=None,
               on_tour=None):
  """view_config: the VIEW_CONFIG dict. open_view: function taking a page
  name (the sidebar's set_view). on_help(): opens the help card.
  get_recent(): (topic name, detail text) of the last topic used, or None.
  Returns (view, refresh); call refresh() before showing Home, and
  view.data["fit"](page width) when the window size changes (a narrow
  window gets the compact layout)."""

  state = {"at": "topics", "about_top": True, "last_snap": 0.0}

  # ================================================== quick-start panel
  continue_icon = ft.Container()
  continue_name = ft.Text("", size=14, weight=ft.FontWeight.BOLD,
                          color=TEXT_PRIMARY, no_wrap=True)
  continue_detail = ft.Text("", size=12, color=TEXT_MUTED, no_wrap=True,
                            overflow=ft.TextOverflow.ELLIPSIS)
  continue_target = {"name": FIRST_TOPIC}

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
    """Show the last topic used (or the first topic on the first launch)."""
    recent = get_recent() if get_recent else None
    if recent and recent[0] in view_config:
      name, detail = recent
    else:
      name, detail = FIRST_TOPIC, "Not opened yet: start here"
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
              _link("Take the tour", "EXPLORE_ROUNDED",
                    lambda e: on_tour() if on_tour else None,
                    icon_first=True),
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

  hero_headline = ft.Text("Watch every step. Read every line.", size=30,
                          weight=ft.FontWeight.BOLD, color=HERO_TEXT)
  hero = ft.Container(
      content=ft.Row(
          [
              ft.Column(
                  [
                      ft.Text("DATA STRUCTURES & ALGORITHMS VISUALIZER",
                              size=12, weight=ft.FontWeight.W_600,
                              color=HERO_SUBTEXT),
                      hero_headline,
                      ft.Text(
                          "Each step is drawn on screen while the matching "
                          "line of code lights up beside it, in Pseudocode, "
                          "C, C++, Java or Python.",
                          size=14, color=HERO_SUBTEXT, max_lines=2,
                          overflow=ft.TextOverflow.ELLIPSIS),
                      ft.Container(height=4),
                      ft.Row(
                          [
                              hero_button(f"Start with {FIRST_TOPIC}",
                                          lambda e: open_view(FIRST_TOPIC),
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
  # Each card has two layouts, and set_compact() shows one of them:
  #   wide:     (icon)  Title                compact:  (icon)
  #                     [tag]                          Title
  #             description (full width)               description
  # Both give the description the card's full width (four cards share a
  # row); the compact one, for a narrow window (see COMPACT_BELOW), also
  # puts the title under the icon so it is never cut. Both stay in the card (one hidden),
  # so the dark-mode switch reaches both.
  def topic_card(name, icon, tag, blurb):
    tag_box = ft.Container(
        content=ft.Text(tag, size=CARD_TAG_SIZE, weight=ft.FontWeight.W_600,
                        color=TEXT_MUTED, no_wrap=True),
        padding=ft.Padding.symmetric(horizontal=10, vertical=3),
        border_radius=13,
        border=ft.Border.all(1, neo_ui.INSET_BORDER),
    )

    def title(size):
      return ft.Text(name, size=size, weight=ft.FontWeight.BOLD,
                     color=TEXT_PRIMARY, no_wrap=True,
                     overflow=ft.TextOverflow.ELLIPSIS)

    def description(lines):
      return ft.Text(blurb, size=CARD_BLURB_SIZE, color=TEXT_MUTED,
                     max_lines=lines, overflow=ft.TextOverflow.ELLIPSIS)

    wide = ft.Column(
        [
            ft.Row(
                [icon_well(icon, CARD_ICON_COLOR, size=CARD_WELL_SIZE,
                           icon_size=round(CARD_WELL_SIZE * 0.47)),
                 ft.Column([title(CARD_TITLE_SIZE), tag_box], spacing=6,
                           tight=True, expand=True,
                           horizontal_alignment=ft.CrossAxisAlignment.START)],
                spacing=14,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            description(3),
        ],
        spacing=12,
        tight=True,
    )
    compact = ft.Column(
        [
            icon_well(icon, CARD_ICON_COLOR, size=COMPACT_WELL_SIZE,
                      icon_size=round(COMPACT_WELL_SIZE * 0.5)),
            title(COMPACT_TITLE_SIZE),
            description(2),
        ],
        spacing=6,
        tight=True,
        alignment=ft.MainAxisAlignment.CENTER,
        visible=False,
        data="compact card",   # (the tests find it by this)
    )
    card = neo_card(
        ft.Column([wide, compact], spacing=0, tight=True,
                  alignment=ft.MainAxisAlignment.CENTER),
        padding=ft.Padding.symmetric(horizontal=22, vertical=16),
        radius=18,
        expand=True,   # width: shares the row; height: fills the row
        ink=True,
        on_click=lambda e: open_view(name),
        alignment=ft.Alignment(-1, 0),
    )
    layouts.append((wide, compact))
    return hand_cursor(_with_hover(card))

  layouts = []   # (wide, compact) of every card
  cards = []
  for name, (icon, kwargs) in view_config.items():
    tag, blurb = TOPIC_INFO.get(name, ("", kwargs.get("subtitle", "")))
    cards.append(topic_card(name, icon, tag, blurb))

  def set_compact(on):
    """The narrow-window layout (on) or the roomy one: smaller cards with
    the description below, and the banner without its little chart (so
    its headline fits on one line and the cards get more height)."""
    for wide, compact in layouts:
      wide.visible, compact.visible = not on, on
    hero_chart.visible = not on
    hero_headline.size = COMPACT_HEADLINE_SIZE if on else 30
    hero.padding = (ft.Padding.symmetric(horizontal=26, vertical=20) if on
                    else ft.Padding.symmetric(horizontal=30, vertical=26))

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

  def fit(width):
    """Pick the layout for this page width (see COMPACT_BELOW). Returns
    True if it changed (then update the page)."""
    on = isinstance(width, (int, float)) and 0 < width < COMPACT_BELOW
    if on == state.get("compact"):
      return False
    state["compact"] = on
    set_compact(on)
    return True

  refresh()
  view = ft.Row(
      [panel, wheel_area],
      spacing=8,
      expand=True,
      vertical_alignment=ft.CrossAxisAlignment.STRETCH,
  )
  view.data = {"fit": fit}   # main.py calls it with the page width
  return view, refresh