"""Landing page for AlgoLens: a welcome message plus one card per topic.

Usage (in main.py):
    from home_page import build_home
    views["Home"] = build_home(VIEW_CONFIG, set_view)
"""

import flet as ft

from neo_ui import (
    hand_cursor,
    TEXT_MUTED,
    TEXT_PRIMARY,
    DIVIDER,
    _is_hover,
    neo_card,
    raised_shadow,
)

CARD_ICON_COLOR = "#821515"
CARD_COLUMNS = 3     # cards per row; they stretch to fill the width
CARD_HEIGHT = 180    # fixed so every card is the same size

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


def build_home(view_config, open_view):
  """view_config: the VIEW_CONFIG dict. open_view: function taking a topic
  name (the same set_view used by the sidebar). Returns the page column."""

  def topic_card(name, icon, blurb):
    card = neo_card(
        ft.Column(
            [
                ft.Icon(icon, size=30, color=CARD_ICON_COLOR),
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
        expand=True,
        height=CARD_HEIGHT,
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
  # onto new rows (wrapping makes them jump when the sidebar opens or closes).
  rows = []
  for i in range(0, len(cards), CARD_COLUMNS):
    row_cards = cards[i:i + CARD_COLUMNS]
    while len(row_cards) < CARD_COLUMNS:
      row_cards.append(ft.Container(expand=True))  # keeps widths equal
    rows.append(ft.Row(row_cards, spacing=20))

  return ft.Column(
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
          ft.Text("Pick a topic to get started", size=15, color=TEXT_MUTED),
          ft.Column(rows, spacing=20),
      ],
      spacing=16,
      expand=True,
      scroll=ft.ScrollMode.AUTO,
  )