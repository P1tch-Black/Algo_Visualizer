"""The About page (design "About 6") and the Help card.

Layout of the About page: two screens that snap, like Home.
  Screen 1 (scroll down, or "Meet the Team", to leave it):
    [ wide team photo (fills the free height)                  ]
    [ About AlgoLens: text + tags          ] [ Adviser (maroon) ]
  Screen 2 (scroll up at its top, or "Back to About", to go back):
    Meet the Team  · 11 members           [All|Frontend|Backend|...]
    [ member card ] [ member card ]
    [ enlarged member card (both columns)  ]   <- after a card is clicked
    [ member card ] [ member card ]

Photos: put them in Images/about/ and they replace the placeholders
automatically (no code change needed):
    Images/about/team.jpg                 the wide team photo (about 21:9)
    Images/about/adviser.jpg              the adviser (square)
    Images/about/dave-john-ferras.jpg     one per member: the full name in
    Images/about/eleija-ganal.jpg         lowercase, spaces become dashes
.png, .jpeg and .webp work too.

Usage (in main.py):
    from about_page import build_about, build_help_overlay
    views["About"] = build_about()
    sections = build_about_sections()   # the short summary on Home
    overlay, show_help, hide_help, help_open = build_help_overlay()

To change the team, edit TEAM and MEMBER_INFO below (keep README.md in sync);
the adviser's details are ADVISER_NAME, ADVISER_TITLE and ADVISER_INFO.
"""

import asyncio
import os
import time

import flet as ft

import neo_ui
from neo_ui import (DIVIDER, TEXT_MUTED, TEXT_PRIMARY, icon_well, neo_card,
                    neo_icon_button)

APP_NAME = "AlgoLens"
APP_VERSION = "1.0"
APP_TAGLINE = "Data Structures & Algorithms Visualizer"
APP_HEADLINE = "Built by students, for students."
APP_ABOUT = (
    "AlgoLens shows how data structures and algorithms work, one step at a "
    "time. Each step is drawn on screen while the matching line of code "
    "lights up beside it, in Pseudocode, C, C++, Java or Python."
)
COURSE = "DSA Final Project"
BUILT_WITH = "Python  ·  Flet"

ADVISER_NAME = "Godofredo L. Jipus Jr."
ADVISER_TITLE = "Project Adviser"
# His card in Meet the Team (fill in "short", "bio" and "worked" when ready).
ADVISER_INFO = dict(
    focus="Guidance & Project Review",
    worked=["Project guidance", "Reviews"],
    short="",
    bio="",
)

# The tags under the About text: (icon name, text)
FACTS = [
    ("SCHOOL_ROUNDED", COURSE),
    ("GROUPS_ROUNDED", "BSCpE 2-1"),
    ("CALENDAR_MONTH_ROUNDED", "S.Y. 2026–2027"),
    ("CODE_ROUNDED", "Built with Python · Flet"),
    ("GRID_VIEW_ROUNDED", "6 topics"),
    ("DESCRIPTION_ROUNDED", "5 languages"),
    ("PEOPLE_ALT_ROUNDED", "11 members"),
]

CARD_ICON_COLOR = "#801414"  # same as the Home cards (dark mode recolors it)
MAROON = "#801414"           # the sidebar color (the same in both themes)
ON_MAROON = "#FAF4EC"        # text on maroon
SHADOW_ROOM = 22  # space around the cards so their shadows aren't cut off

CARD_HEIGHT = 168       # height of a member card before it is enlarged
PORTRAIT = (112, 136)   # member card photo (width, height)
BIG_PORTRAIT = (240, 296)  # enlarged card photo
GRID_GAP = 20
OPEN_FADE_MS = 280

PHOTO_DIR = "about"   # inside the Images folder
_IMAGES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Images")


def _icon(name, fallback="CIRCLE"):
  return getattr(ft.Icons, name, getattr(ft.Icons, fallback))


# (group title, icon name, [(name, "Title · Focus"), ...])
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
    ("QA", "VERIFIED_ROUNDED", [
        ("Rud Christian Tiu",
         "QA / QC Tester · Functional Testing & Quality Control"),
        ("Aron Jorda", "QA / QC Tester · Functional Testing & Quality Control"),
        ("Drew Justin Bantan",
         "QA / QC Tester · Functional Testing & Quality Control"),
    ]),
]

# Extra details shown on a member's card. Fill in "short" (two lines on the
# small card), "bio" (a paragraph on the enlarged card) and "favorite"
# (their favorite topic) when the team sends them. Empty = a placeholder.
MEMBER_INFO = {
    "Dave John Ferras": dict(worked=["UI/UX design", "Integration"]),
    "Vensiel Rabaya": dict(worked=["Logo", "Splash screen"]),
    "Dyanna Rose Laurencio": dict(worked=["Logo", "Splash screen"]),
    "Alexa Thea Delana": dict(worked=["Linked List", "Stacks"]),
    "Ralph Vincent Fuerzas": dict(worked=["Dijkstra's", "Trees"]),
    "Eleija Ganal": dict(worked=["Sorting", "Queues"]),
    "Josh Nolasco": dict(worked=["Documentation"]),
    "Missie Tulo": dict(worked=["Documentation"]),
    "Rud Christian Tiu": dict(worked=["Testing", "Quality control"]),
    "Aron Jorda": dict(worked=["Testing", "Quality control"]),
    "Drew Justin Bantan": dict(worked=["Testing", "Quality control"]),
}
SHORT_PLACEHOLDER = "A short line about them is coming soon."
BIO_PLACEHOLDER = ("Their story is coming soon: what they worked on, what "
                   "they learned, and their favorite part of building "
                   "AlgoLens.")

FILTERS = ["All", "Adviser", "Frontend", "Backend", "Documentation", "QA"]

# How Meet the Team is laid out:
#   "groups"  one section per role (icon + name + count), tall portrait
#             cards, TALL_COLUMNS per row
#   "pairs"   one list, wide cards two per row (photo on the left)
# Either way, clicking a card enlarges it across the row.
TEAM_LAYOUT = "groups"
TALL_COLUMNS = 4
TALL_PHOTO_HEIGHT = 190
TALL_CARD_HEIGHT = 372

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
# Photos (a placeholder until the real file is added)
# ---------------------------------------------------------
def _slug(name):
  return "-".join(name.lower().replace(".", "").replace("'", "").split())


def _photo_src(base):
  """'about/<base>.jpg' (relative to Images) if that photo exists."""
  for ext in (".jpg", ".jpeg", ".png", ".webp"):
    rel = f"{PHOTO_DIR}/{base}{ext}"
    if os.path.isfile(os.path.join(_IMAGES, PHOTO_DIR, base + ext)):
      return rel
  return None


def _cover_fit():
  fit = getattr(ft, "BoxFit", None) or getattr(ft, "ImageFit", None)
  return getattr(fit, "COVER", None) if fit else None


def _clip():
  clip = getattr(ft, "ClipBehavior", None)
  return getattr(clip, "ANTI_ALIAS", None) if clip else None


def _initials(name):
  words = [w for w in name.replace(".", "").split() if w[0].isupper()]
  words = [w for w in words if w not in ("Jr", "Sr", "II", "III")]
  return (words[0][0] + words[-1][0]) if len(words) > 1 else name[:2].upper()


def _photo(base, width, height, radius, initials=None, label=None,
           initials_size=28):
  """The photo `base` from Images/about, or a soft placeholder showing the
  person's initials (or a camera icon and `label`)."""
  src = _photo_src(base)
  box = ft.Container(width=width, height=height, border_radius=radius,
                     alignment=ft.Alignment(0, 0))
  if src:
    box.content = ft.Image(src=src, fit=_cover_fit(), width=width,
                           height=height)
    box.clip_behavior = _clip()
    box.alignment = None   # no alignment: the photo is stretched to fill the
                           # box (then COVER crops it), instead of shrinking
    box.border = ft.Border.all(1, neo_ui.INSET_BORDER)
    return box
  if initials:
    parts = [ft.Text(initials, size=initials_size, weight=ft.FontWeight.W_800,
                     color=CARD_ICON_COLOR)]
  else:
    parts = [ft.Icon(_icon("PHOTO_CAMERA_OUTLINED", "PHOTO_CAMERA"), size=40,
                     color=TEXT_MUTED)]
  if label:
    parts.append(ft.Text(label, size=12, color=TEXT_MUTED,
                         text_align=ft.TextAlign.CENTER))
  box.content = ft.Column(parts, spacing=6, tight=True,
                          horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                          alignment=ft.MainAxisAlignment.CENTER)
  neo_ui.make_inset(box)
  return box


# ---------------------------------------------------------
# Screen 1: team photo, About card, Adviser card
# ---------------------------------------------------------
def _small_caps(text, color=CARD_ICON_COLOR):
  return ft.Text(text, size=12, weight=ft.FontWeight.BOLD, color=color,
                 style=ft.TextStyle(letter_spacing=1.2))


def _tag(icon, text):
  pill = ft.Container(
      content=ft.Row(
          [ft.Icon(_icon(icon), size=15, color=CARD_ICON_COLOR),
           ft.Text(text, size=13, weight=ft.FontWeight.W_600,
                   color=TEXT_PRIMARY)],
          spacing=8, tight=True),
      padding=ft.Padding.symmetric(horizontal=14, vertical=7),
      border_radius=16,
  )
  neo_ui.make_inset(pill)
  return pill


def _about_card():
  return neo_card(
      ft.Column(
          [
              _small_caps("ABOUT ALGOLENS"),
              ft.Text(APP_HEADLINE, size=24, weight=ft.FontWeight.W_800,
                      color=TEXT_PRIMARY),
              ft.Text(APP_ABOUT, size=14, color=TEXT_PRIMARY),
              ft.Container(height=2),
              ft.Row([_tag(i, t) for i, t in FACTS], wrap=True, spacing=10,
                     run_spacing=10),
          ],
          spacing=10,
          tight=True,
      ),
      padding=ft.Padding.symmetric(horizontal=28, vertical=24),
      radius=24,
      expand=3,
  )


def _adviser_card(on_meet_team):
  avatar = _photo("adviser", 76, 76, 38, initials=_initials(ADVISER_NAME),
                  initials_size=24)
  avatar.border = ft.Border.all(2, "#80FAF4EC")
  if not _photo_src("adviser"):
    avatar.gradient = None
    avatar.bgcolor = ON_MAROON

  parts = [
      _small_caps("ADVISER", ON_MAROON),
      ft.Row(
          [
              avatar,
              ft.Column(
                  [ft.Text(ADVISER_NAME, size=18, weight=ft.FontWeight.BOLD,
                           color=ON_MAROON),
                   ft.Text(ADVISER_TITLE, size=13, color=ON_MAROON)],
                  spacing=2, tight=True, expand=True),
          ],
          spacing=16,
          vertical_alignment=ft.CrossAxisAlignment.CENTER,
      ),
  ]
  if on_meet_team:
    button = ft.Container(
        content=ft.Row(
            [ft.Text("Meet the Team", size=14, weight=ft.FontWeight.BOLD,
                     color=MAROON),
             ft.Icon(_icon("ARROW_DOWNWARD_ROUNDED"), size=16, color=MAROON)],
            spacing=8, tight=True),
        padding=ft.Padding.symmetric(horizontal=18, vertical=11),
        border_radius=22,
        bgcolor=ON_MAROON,
        on_click=lambda e: on_meet_team(),
    )
    neo_ui.add_press_effect(button)
    neo_ui.hand_cursor(button)
    parts.append(ft.Row([button]))

  card = ft.Container(
      content=ft.Column(parts, spacing=14, tight=True,
                        alignment=ft.MainAxisAlignment.CENTER),
      padding=24,
      border_radius=24,
      bgcolor=MAROON,
      expand=1,
  )
  card.shadow = neo_ui.raised_shadow(8, 18)
  return card


# ---------------------------------------------------------
# Home's About summary (the original layout, plus the adviser)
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
  """The short About summary for the bottom of Home: the description card,
  "The Team" title, the adviser and the team cards. Each call builds new
  controls. (The full About page is build_about.)"""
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
  # The adviser across the top, then two team cards per row, same width.
  adviser = _team_card("Adviser", "SCHOOL_ROUNDED",
                       [(ADVISER_NAME, ADVISER_TITLE)])
  cards = [_team_card(*group) for group in TEAM]
  rows = [ft.Row([adviser])] + [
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


# ---------------------------------------------------------
# Screen 2: Meet the Team
# ---------------------------------------------------------
def _team_groups():
  """Meet the Team's sections: the adviser first, then TEAM. (TEAM alone is
  the students, used for the Home summary and the member counts.)"""
  adviser = ("Adviser", "SCHOOL_ROUNDED",
             [(ADVISER_NAME, f'{ADVISER_TITLE} · {ADVISER_INFO["focus"]}')])
  return [adviser] + TEAM


def _members():
  out = []
  for group, _icon_name, people in _team_groups():
    for name, role in people:
      title, _, focus = role.partition(" · ")
      info = ADVISER_INFO if group == "Adviser" else MEMBER_INFO.get(name, {})
      photo = "adviser" if group == "Adviser" else _slug(name)
      out.append(dict(group=group, name=name, title=title, focus=focus,
                      photo=photo,
                      worked=info.get("worked", []),
                      short=info.get("short") or SHORT_PLACEHOLDER,
                      bio=info.get("bio") or BIO_PLACEHOLDER,
                      favorite=info.get("favorite", "")))
  return out


def _group_pill(text, filled=False):
  pill = ft.Container(
      content=ft.Text(text, size=11.5, weight=ft.FontWeight.BOLD,
                      color=ON_MAROON if filled else TEXT_MUTED),
      padding=ft.Padding.symmetric(horizontal=10, vertical=3),
      border_radius=10,
  )
  if filled:
    pill.bgcolor = MAROON
  else:
    pill.border = ft.Border.all(1, neo_ui.INSET_BORDER)
  return ft.Row([pill])


def _chip(text):
  chip = ft.Container(
      content=ft.Text(text, size=12.5, weight=ft.FontWeight.W_600,
                      color=TEXT_PRIMARY),
      padding=ft.Padding.symmetric(horizontal=12, vertical=6),
      border_radius=14,
  )
  neo_ui.make_inset(chip)
  return chip


def _small_card(m, on_open):
  first = m["name"].split()[0]
  card = ft.Container(
      content=ft.Row(
          [
              _photo(m["photo"], *PORTRAIT, 16,
                     initials=_initials(m["name"]), label="Photo"),
              ft.Column(
                  [
                      _group_pill(m["group"]),
                      ft.Text(m["name"], size=16, weight=ft.FontWeight.BOLD,
                              color=TEXT_PRIMARY, max_lines=1,
                              overflow=ft.TextOverflow.ELLIPSIS),
                      ft.Text(f'{m["title"]} · {m["focus"]}', size=12.5,
                              weight=ft.FontWeight.W_600,
                              color=CARD_ICON_COLOR, max_lines=2,
                              overflow=ft.TextOverflow.ELLIPSIS),
                      ft.Text(m["short"], size=12.5, color=TEXT_MUTED,
                              max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                      ft.Row(
                          [ft.Text(f"More about {first}", size=12.5,
                                   weight=ft.FontWeight.BOLD,
                                   color=CARD_ICON_COLOR),
                           ft.Icon(_icon("CHEVRON_RIGHT_ROUNDED"), size=16,
                                   color=CARD_ICON_COLOR)],
                          spacing=2, tight=True),
                  ],
                  spacing=4,
                  expand=True,
              ),
          ],
          spacing=18,
          vertical_alignment=ft.CrossAxisAlignment.START,
      ),
      padding=16,
      border_radius=22,
      height=CARD_HEIGHT,
  )
  return _clickable_card(card, on_open, first)


def _clickable_card(card, on_open, first):
  """Hover lifts the card a little; a click enlarges it."""
  card.on_click = lambda e: on_open()
  card.tooltip = f"More about {first}"
  neo_ui.make_raised(card)

  def on_hover(e):
    lifted = neo_ui._is_hover(e)
    card.shadow = (neo_ui.raised_shadow(9, 18) if lifted
                   else neo_ui.raised_shadow())
    neo_ui._safe_update(card)

  card.on_hover = on_hover
  neo_ui.add_press_effect(card)
  neo_ui.hand_cursor(card)
  return card


def _tall_card(m, on_open):
  """A portrait card: photo on top, then name, title, focus and a line."""
  first = m["name"].split()[0]
  photo = _photo(m["photo"], None, TALL_PHOTO_HEIGHT, 14,
                 initials=_initials(m["name"]), label="Portrait photo",
                 initials_size=30)
  card = ft.Container(
      content=ft.Column(
          [
              photo,
              ft.Text(m["name"], size=15.5, weight=ft.FontWeight.BOLD,
                      color=TEXT_PRIMARY, max_lines=1,
                      overflow=ft.TextOverflow.ELLIPSIS),
              ft.Text(m["title"], size=12.5, weight=ft.FontWeight.W_600,
                      color=CARD_ICON_COLOR, max_lines=1,
                      overflow=ft.TextOverflow.ELLIPSIS),
              ft.Text(m["focus"], size=12.5, color=TEXT_MUTED, max_lines=2,
                      overflow=ft.TextOverflow.ELLIPSIS),
              ft.Text(m["short"], size=12.5, color=TEXT_PRIMARY, max_lines=2,
                      overflow=ft.TextOverflow.ELLIPSIS),
          ],
          spacing=8,
          horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
      ),
      padding=ft.Padding.only(left=14, right=14, top=14, bottom=18),
      border_radius=20,
      height=TALL_CARD_HEIGHT,
  )
  return _clickable_card(card, on_open, first)


def _big_card(m, on_close):
  close_btn = neo_icon_button(_icon("CLOSE_ROUNDED"), "Close", size=40,
                              on_click=lambda e: on_close())
  details = [
      ft.Column([_small_caps("WORKED ON", TEXT_MUTED),
                 ft.Row([_chip(w) for w in m["worked"]], wrap=True,
                        spacing=8, run_spacing=8)],
                spacing=8, tight=True),
  ]
  if m["favorite"]:
    details.append(
        ft.Column([_small_caps("FAVORITE TOPIC", TEXT_MUTED),
                   ft.Text(m["favorite"], size=14, weight=ft.FontWeight.W_600,
                           color=TEXT_PRIMARY)],
                  spacing=8, tight=True))
  text = ft.Column(
      [
          ft.Row([_group_pill(m["group"], filled=True),
                  ft.Container(expand=True), close_btn],
                 vertical_alignment=ft.CrossAxisAlignment.START),
          ft.Text(m["name"], size=26, weight=ft.FontWeight.W_800,
                  color=TEXT_PRIMARY),
          ft.Text(f'{m["title"]} · {m["focus"]}', size=15,
                  weight=ft.FontWeight.W_600, color=CARD_ICON_COLOR),
          ft.Text(m["bio"], size=14, color=TEXT_PRIMARY),
          ft.Container(height=4),
          ft.Row(details, spacing=28, wrap=True, run_spacing=12,
                 vertical_alignment=ft.CrossAxisAlignment.START),
      ],
      spacing=8,
      tight=True,
      expand=True,
  )
  card = ft.Container(
      content=ft.Row(
          [_photo(m["photo"], *BIG_PORTRAIT, 22,
                  initials=_initials(m["name"]), label="Photo",
                  initials_size=56),
           text],
          spacing=28,
          vertical_alignment=ft.CrossAxisAlignment.START,
      ),
      padding=24,
      border_radius=26,
      opacity=1,
      animate_opacity=ft.Animation(OPEN_FADE_MS, ft.AnimationCurve.EASE_OUT),
  )
  neo_ui.make_raised(card, 10, 22)
  card.border = ft.Border.all(2, MAROON)
  return card


def _group_header(title, icon, count):
  note = (ADVISER_TITLE if title == "Adviser"
          else f"{count} member{'s' if count != 1 else ''}")
  return ft.Row(
      [icon_well(_icon(icon), CARD_ICON_COLOR, size=34, icon_size=17),
       ft.Text(title, size=17, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
       ft.Text(note, size=12.5, color=TEXT_MUTED)],
      spacing=10,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
  )


def _build_team(style=None):
  """The 'Meet the Team' header and cards (style: "groups" or "pairs",
  default TEAM_LAYOUT). Every card is built once and only shown, hidden or
  moved, so the dark-mode switch reaches all of them."""
  style = style or TEAM_LAYOUT
  groups = style == "groups"
  columns = TALL_COLUMNS if groups else 2
  members = _members()
  state = {"filter": "All", "open": None}

  count = ft.Text("", size=13, color=TEXT_MUTED)
  grid = ft.Column(spacing=26 if groups else GRID_GAP)
  parked = ft.Column(visible=False)   # whatever the filter hides

  for i, m in enumerate(members):
    make_small = _tall_card if groups else _small_card
    small = make_small(m, lambda i=i: toggle(i))
    big = _big_card(m, lambda i=i: toggle(i))
    big.visible = False
    m["small"], m["big"] = small, big
    m["holder"] = ft.Column(
        [small, big], spacing=0, tight=True, expand=True,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

  headers = {}
  for title, icon, people in _team_groups():
    headers[title] = _group_header(title, icon, len(people))

  def card_rows(group_members):
    """Rows of `columns` cards. The opened card gets a row of its own,
    placed where its row was, so the cards around it stay in order."""
    rows = []
    rest = [m for m in group_members if m is not state["open"]]
    open_at = None
    if state["open"] in group_members:
      open_at = group_members.index(state["open"]) // columns
    for r in range(0, max(len(rest), 1), columns):
      if open_at is not None and r // columns == open_at:
        rows.append(ft.Row([state["open"]["holder"]]))
        open_at = None
      chunk = [m["holder"] for m in rest[r:r + columns]]
      if chunk:
        chunk += [ft.Container(expand=True)
                  for _ in range(columns - len(chunk))]
        rows.append(ft.Row(chunk, spacing=GRID_GAP,
                           vertical_alignment=ft.CrossAxisAlignment.START))
    if open_at is not None:   # it was in the last row
      rows.append(ft.Row([state["open"]["holder"]]))
    return rows

  def layout():
    shown = [m for m in members
             if state["filter"] in ("All", m["group"])]
    students = sum(len(people) for _g, _i, people in TEAM)
    if state["filter"] == "All":
      count.value = f"Adviser and {students} members"
    elif state["filter"] == "Adviser":
      count.value = ADVISER_TITLE
    else:
      count.value = f'{len(shown)} in {state["filter"]}'

    for m in members:
      is_open = m is state["open"]
      m["small"].visible = not is_open
      m["big"].visible = is_open
    if groups:
      blocks = []
      for title, _icon_name, _people in _team_groups():
        in_group = [m for m in shown if m["group"] == title]
        if in_group:
          blocks.append(ft.Column([headers[title]] + card_rows(in_group),
                                  spacing=14))
      grid.controls = blocks
    else:
      grid.controls = card_rows(shown)
    parked.controls = (
        [m["holder"] for m in members if m not in shown]
        + [h for t, h in headers.items()
           if not (groups and any(m["group"] == t for m in shown))])

  async def fade_in(card):
    await asyncio.sleep(0.02)
    card.opacity = 1
    neo_ui._safe_update(card)

  def toggle(i):
    m = members[i]
    state["open"] = None if state["open"] is m else m
    layout()
    if state["open"] is m:
      m["big"].opacity = 0
    neo_ui._safe_update(section)
    if state["open"] is m:
      neo_ui._run_quietly(fade_in(m["big"]))

  def on_filter(name):
    state["filter"] = name
    state["open"] = None
    layout()
    neo_ui._safe_update(section)

  chips, _get = neo_ui.neo_chip_group(FILTERS, "All", on_filter)
  filters = neo_ui.segmented(chips)

  header = ft.Row(
      [
          ft.Row(
              [ft.Text("Meet the Team", size=24, weight=ft.FontWeight.W_800,
                       color=TEXT_PRIMARY),
               count],
              spacing=12,
              vertical_alignment=ft.CrossAxisAlignment.END,
              tight=True,
          ),
          filters,
      ],
      alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
      wrap=True,
      run_spacing=12,
  )
  layout()
  section = ft.Column([header, grid, parked], spacing=18)
  section.data = {"toggle": toggle, "filter": on_filter}   # for the tests
  return section


def build_about():
  """The About page: what the app is, who guided it, and who made it.

  Two screens that snap, like Home: (1) the team photo with the About and
  Adviser cards, (2) Meet the Team. Scrolling down on screen 1 glides to
  the team; scrolling up at the top of the team list glides back. The
  Adviser card's "Meet the Team" button does the same."""
  # Home's snap timing and wheel reader, so both pages feel the same.
  # (Imported here: home_page imports this file, so a top-level import
  # would be circular.)
  from home_page import SNAP_COOLDOWN, SNAP_CURVE, SNAP_MS, _link, _wheel_dy

  state = {"at": "intro", "team_top": True, "last_snap": 0.0}

  # ---- screen 1: photo (fills the free height) + the two cards
  photo = _photo("team", None, None, 26,
                 label="Team photo goes here  ·  Images/about/team.jpg "
                       "(wide, about 21:9)")
  photo.expand = True
  if not _photo_src("team"):
    photo.content.controls[1].size = 14
  cards = ft.Row(
      [_about_card(), _adviser_card(lambda: go("team"))],
      spacing=20,
      vertical_alignment=ft.CrossAxisAlignment.START,
  )
  intro = ft.Container(
      content=ft.Column([photo, cards], spacing=20,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
      padding=ft.Padding.only(left=SHADOW_ROOM, right=SHADOW_ROOM,
                              top=SHADOW_ROOM - 6, bottom=SHADOW_ROOM),
  )

  # ---- screen 2: Meet the Team (scrolls on its own)
  def on_team_scroll(e):
    pixels = getattr(e, "pixels", None)
    if isinstance(pixels, (int, float)):
      state["team_top"] = pixels <= 1

  back = _link("Back to About", "KEYBOARD_ARROW_UP_ROUNDED",
               lambda e: go("intro"), icon_first=True)
  team_scroll = ft.Column(
      [
          ft.Container(
              content=ft.Column(
                  [ft.Row([back], alignment=ft.MainAxisAlignment.CENTER),
                   _build_team()],
                  spacing=12,
                  horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
              ),
              padding=ft.Padding.only(left=SHADOW_ROOM, right=SHADOW_ROOM,
                                      top=6, bottom=SHADOW_ROOM + 8),
          ),
      ],
      expand=True,
      scroll=ft.ScrollMode.AUTO,
      on_scroll=on_team_scroll,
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

  intro_layer = layer(intro, 0, 1)
  team_layer = layer(team_scroll, 1, 0)

  def go(where):
    if where == state["at"]:
      return
    state["at"] = where
    state["last_snap"] = time.monotonic()
    to_team = where == "team"
    intro_layer.offset = ft.Offset(0, -1 if to_team else 0)
    intro_layer.opacity = 0 if to_team else 1
    team_layer.offset = ft.Offset(0, 0 if to_team else 1)
    team_layer.opacity = 1 if to_team else 0
    if not to_team:
      state["team_top"] = True
      try:
        neo_ui._run_quietly(team_scroll.scroll_to(offset=0, duration=0))
      except Exception:
        pass
    neo_ui._safe_update(screens)

  def on_wheel(e):
    if time.monotonic() - state["last_snap"] < SNAP_COOLDOWN:
      return
    dy = _wheel_dy(e)
    if state["at"] == "intro" and dy > 0:
      go("team")
    elif state["at"] == "team" and dy < 0 and state["team_top"]:
      go("intro")

  screens = ft.Container(
      content=ft.Stack([intro_layer, team_layer], expand=True),
      expand=True,
      clip_behavior=ft.ClipBehavior.HARD_EDGE,  # hide the waiting screen
  )
  view = ft.GestureDetector(content=screens, on_scroll=on_wheel, expand=True)
  view.data = {"go": go, "state": state}   # for the tests
  return view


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