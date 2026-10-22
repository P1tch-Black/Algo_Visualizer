"""Landing page for AlgoLens: a welcome message, the topic cards, and the
About content (description + team).

The welcome title stays at the top. Below it are two "screens" that snap:
    1. Topics: the six cards, sized to fill the space exactly
    2. About:  the description and team cards (this one scrolls)
Scrolling down on the topics glides to About; scrolling up at the top of
About snaps back to the topics. There are also buttons for both.

Usage (in main.py):
    from home_page import build_home
    views["Home"] = build_home(VIEW_CONFIG, set_view)
"""

import time

import flet as ft

import neo_ui
from about_page import SHADOW_ROOM, build_about_sections

from neo_ui import (
    hand_cursor,
    icon_well,
    TEXT_MUTED,
    TEXT_PRIMARY,
    DIVIDER,
    _is_hover,
    neo_card,
    raised_shadow,
)

CARD_ICON_COLOR = "#821515"
CARD_COLUMNS = 3     # cards per row; they stretch to fill the width
# SHADOW_ROOM (from about_page.py) is the space around the cards, so their
# shadows aren't cut off; Home and About share it so their titles line up.

# The snap between the two screens.
SNAP_MS = 520        # how long the glide takes
SNAP_CURVE = ft.AnimationCurve.EASE_OUT_CUBIC  # fast start, gentle landing
SNAP_COOLDOWN = 0.7  # seconds to ignore the wheel after a snap (so one
                     # flick of the wheel doesn't bounce straight back)

# Short description shown on each topic card. Any topic missing here falls
# back to its subtitle from VIEW_CONFIG.
TOPIC_BLURBS = {
    "Sorting": "Watch bubble, selection, insertion, merge, counting, radix and quick sort step by step.",
    "Linked List": "Singly, doubly and circular lists: insert, delete, search and traverse.",
    "Stacks": "See LIFO in action with push, pop and peek.",
    "Queues": "See FIFO in action with enqueue and dequeue.",
    "Trees": "Follow pre-order, in-order and post-order traversals.",
    "Dijkstra's": "Find the shortest path across a weighted graph.",
}


def _icon(name, fallback="CIRCLE"):
  return getattr(ft.Icons, name, getattr(ft.Icons, fallback))


def _wheel_dy(e):
  """Up/down movement of a mouse-wheel event (> 0 = scrolling down).
  The attribute name differs between Flet versions."""
  delta = getattr(e, "scroll_delta", None)
  if delta is not None and getattr(delta, "y", None) is not None:
    return delta.y
  for name in ("scroll_delta_y", "delta_y"):
    value = getattr(e, name, None)
    if isinstance(value, (int, float)):
      return value
  return 0


def _link(text, icon_name, on_click, icon_first=False):
  """A small text button like "About & team ⌄"."""
  icon = ft.Icon(_icon(icon_name), size=18, color=TEXT_MUTED)
  label = ft.Text(text, size=13, weight=ft.FontWeight.W_500, color=TEXT_MUTED)
  link = ft.Container(
      content=ft.Row([icon, label] if icon_first else [label, icon],
                     spacing=4, tight=True),
      padding=ft.Padding.symmetric(horizontal=12, vertical=6),
      border_radius=14,
      on_click=on_click,
  )
  return hand_cursor(link)


def build_home(view_config, open_view):
  """view_config: the VIEW_CONFIG dict. open_view: function taking a topic
  name (the same set_view used by the sidebar). Returns the page column."""

  def topic_card(name, icon, blurb):
    card = neo_card(
        ft.Column(
            [
                icon_well(icon, CARD_ICON_COLOR),
                ft.Text(
                    name,
                    size=17,
                    weight=ft.FontWeight.BOLD,
                    color=TEXT_PRIMARY,
                ),
                ft.Text(blurb, size=13, color=TEXT_MUTED),
            ],
            spacing=8,
            tight=True,
        ),
        padding=20,
        radius=18,
        expand=True,   # width: shares the row; height: fills the row
        ink=True,
        on_click=lambda e: open_view(name),
    )

    def on_hover(e):
      e.control.shadow = (
          raised_shadow(8, 16) if _is_hover(e) else raised_shadow(6, 12)
      )
      e.control.update()

    card.on_hover = on_hover
    return hand_cursor(card)  # hand pointer over the card

  cards = [
      topic_card(
          name,
          icon,
          TOPIC_BLURBS.get(name, kwargs.get("subtitle", "")),
      )
      for name, (icon, kwargs) in view_config.items()
  ]

  # A fixed grid: cards resize smoothly with the panel instead of wrapping
  # onto new rows. Each row takes an equal share of the height, so the
  # cards always fit the screen exactly.
  rows = []
  for i in range(0, len(cards), CARD_COLUMNS):
    row_cards = cards[i:i + CARD_COLUMNS]
    while len(row_cards) < CARD_COLUMNS:
      row_cards.append(ft.Container(expand=True))  # keeps widths equal
    rows.append(ft.Row(row_cards, spacing=24, expand=True,
                       vertical_alignment=ft.CrossAxisAlignment.STRETCH))

  # ------------------------------------------------ frozen: welcome title
  welcome = ft.Container(
      content=ft.Column(
          [
              ft.Column(
                  [
                      ft.Text(
                          "Welcome to AlgoLens",
                          size=28,
                          weight=ft.FontWeight.BOLD,
                          color=TEXT_PRIMARY,
                      ),
                      ft.Text(
                          "Data Structures & Algorithms Visualizer",
                          size=14,
                          color=TEXT_MUTED,
                      ),
                  ],
                  spacing=4,
              ),
              ft.Divider(height=10, color=DIVIDER),
          ],
          spacing=12,
      ),
      padding=ft.Padding.only(left=SHADOW_ROOM, right=SHADOW_ROOM),
  )

  state = {"at": "topics", "about_top": True, "last_snap": 0.0}

  # ------------------------------------------------ screen 1: topics
  to_about = _link("About & team", "KEYBOARD_ARROW_DOWN_ROUNDED",
                   lambda e: go("about"))
  topics_screen = ft.Container(
      content=ft.Column(
          [
              ft.Text("Pick a topic to get started", size=15,
                      color=TEXT_MUTED),
              ft.Column(rows, spacing=24, expand=True),
              ft.Row([to_about], alignment=ft.MainAxisAlignment.CENTER),
          ],
          spacing=14,
          expand=True,
          horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
      ),
      padding=ft.Padding.only(left=SHADOW_ROOM, right=SHADOW_ROOM,
                              top=SHADOW_ROOM, bottom=4),
  )

  # ------------------------------------------------ screen 2: about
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

  # Both screens sit on top of each other; the hidden one waits just below
  # (or above) the visible one and slides in when it's its turn.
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
      # Next time About opens, it starts from its top.
      state["about_top"] = True
      try:
        neo_ui._run_quietly(about_scroll.scroll_to(offset=0, duration=0))
      except Exception:
        pass
    neo_ui._safe_update(screens)

  def on_wheel(e):
    if time.monotonic() - state["last_snap"] < SNAP_COOLDOWN:
      return  # still settling from the last snap
    dy = _wheel_dy(e)
    if state["at"] == "topics" and dy > 0:
      go("about")
    elif state["at"] == "about" and dy < 0 and state["about_top"]:
      go("topics")  # scrolled up past the top of About: snap back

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
  return ft.Column([welcome, wheel_area], spacing=0, expand=True)