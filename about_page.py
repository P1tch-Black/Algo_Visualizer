"""The About page (design "About 6") and the Help card.

Layout of the About page: two screens that snap, like Home.
  Screen 1 (scroll down, or "Meet the Team", to leave it):
    [ wide team photo (fills the free height)                  ]
    [ About AlgoLens: text + tags          ] [ Adviser (maroon) ]
  Screen 2 (scroll up at its top, or "Back to About", to go back):
    Meet the Team  · Adviser and 10 members          [All|Frontend|Backend|...]
    [ member card ] [ member card ]
    [ panel: the enlarged card ...........  ]   <- slides open on a click
    [ member card ] [ member card ]

Photos: put them in Images/about/ and they replace the placeholders
automatically (no code change needed):
    Images/about/team.jpg                 the wide team photo
    Images/about/adviser.png              the adviser (Meet the Team card)
    Images/about/adviser-avatar.png       his head and shoulders (the round
                                          photo on the Adviser card)
    Images/about/dave-john-ferras.jpg     one per member: the full name in
    Images/about/eleija-ganal.jpg         lowercase, spaces become dashes
.png, .jpeg and .webp work too. Cut-out photos (transparent background) sit
on the card's own backdrop, so they suit light and dark mode; they are
cropped from the top, so heads are never cut off.

Usage (in main.py):
    from about_page import build_about, build_help_overlay
    views["About"] = build_about()
    sections = build_about_sections()   # the short summary on Home
    overlay, show_help, hide_help, help_open = build_help_overlay()

To change the team, edit TEAM and MEMBER_INFO below (keep README.md in sync);
the adviser's details are ADVISER_NAME, ADVISER_TITLE and ADVISER_INFO.
"""

import asyncio
import math
import os
import time
import unicodedata

import flet as ft

import neo_ui
import palette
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

# Shown in the Help card's "Disclaimer & Privacy" tab (also opened from the
# About card). Keep it true to what the app does; update it if that changes.
DISCLAIMER = [
    "AlgoLens is a student project made for learning, as the final project "
    "for our Data Structures and Algorithms course. It is not a commercial "
    "product.",
    "The drawings, step messages and code samples are simplified to make each "
    "algorithm easy to follow. They are meant for studying and may differ "
    "from the versions used in real software, so check them before using "
    "them elsewhere.",
    "AlgoLens is provided \"as is\", without warranty of any kind, under the "
    "MIT License. Python, Flet and the other names mentioned in the app "
    "belong to their owners; AlgoLens is not affiliated with them.",
]
PRIVACY = [
    ("CLOUD_OFF_ROUNDED",
     "AlgoLens works on your computer only. It has no accounts, no ads and "
     "no tracking, and it does not send anything over the internet."),
    ("SAVE_ROUNDED",
     "It saves only your settings (theme, last page, speed and code "
     "language) in a small file on this computer: AlgoLens\\settings.json "
     "in your AppData folder on Windows, or ~/AlgoLens/settings.json on "
     "macOS. Delete that file to go back to the defaults."),
    ("EDIT_NOTE_ROUNDED",
     "The values you type (numbers, list items, tree values) stay in the app "
     "while it is open and are never saved or shared."),
    ("GROUPS_ROUNDED",
     "The names and photos on the About page belong to the AlgoLens team "
     "and are shown only to credit the people who made the project."),
]
BUILT_WITH = "Python  ·  Flet"

ADVISER_NAME = "Engr. Godofredo L. Jipus Jr."
ADVISER_TITLE = "Project Adviser"
# His card in Meet the Team (fill in "short", "bio" and "worked" when ready).
# The professional background below shows on his enlarged card; a list left
# empty is simply not shown. Members can have the same keys (MEMBER_INFO).
ADVISER_INFO = dict(
    focus="Guidance & Project Review",
    worked=["Project guidance", "Reviews"],
    short="",
    bio="",
    education=[
        "BS Computer Engineering",
        "BS Electronics and Communications Engineering",
    ],
    teaches=[
        "Computer Fundamentals and Programming",
        "Object-Oriented Programming",
        "Data Structures and Algorithms",
        "Software Design",
        "Logic Circuits and Switching Theory",
        "Digital Signal Processing",
        "Feedback and Control Systems",
        "Computer Architecture and Organization",
        "Microcontrollers / Microprocessors",
    ],
    interests=["Software Analysis and Design", "Circuit Analysis and Design",
               "Embedded Systems", "Artificial Intelligence",
               "Machine Learning"],
)

# The tags under the About text: (icon name, text)
FACTS = [
    ("SCHOOL_ROUNDED", COURSE),
    ("GROUPS_ROUNDED", "BSCpE 2-1"),
    ("CALENDAR_MONTH_ROUNDED", "S.Y. 2026–2027"),
    ("CODE_ROUNDED", "Built with Python · Flet"),
    ("GRID_VIEW_ROUNDED", "6 topics"),
    ("DESCRIPTION_ROUNDED", "5 languages"),
    ("PEOPLE_ALT_ROUNDED", "members"),   # the count is filled in below TEAM
]

# Colors (palette.py explains which ones dark mode changes).
CARD_ICON_COLOR = palette.LIGHT["CARD_ICON"]   # icons and red text: themed
MAROON = palette.MAROON                # card backgrounds: same in both themes
ON_MAROON = palette.CREAM_ON_MAROON    # text on maroon
MAROON_INK = palette.MAROON_FIXED      # maroon text on cream, both themes
SHADOW_ROOM = 22  # space around the cards so their shadows aren't cut off

CARD_HEIGHT = 168       # height of a member card before it is enlarged
PORTRAIT = (112, 136)   # member card photo (width, height)
BIG_PORTRAIT = (280, 360)  # enlarged card photo
# Cut-out photos with wide empty margins look small in their box: these are
# zoomed in on the enlarged card (from the top, so the head is never cut).
BIG_ZOOM = {"adviser": 1.35}
GRID_GAP = 20
# Opening a member card: the card itself grows to the full row width (the
# cards beside it squeeze away or are pushed out), then those cards slide
# into a new row that opens below it; closing plays it backwards. See
# toggle in _build_team.
GROW_MS = 480        # the card growing / shrinking
ROW_MS = 380         # the row of moved cards sliding open / shut
PANEL_CURVE = ft.AnimationCurve.EASE_IN_OUT_CUBIC
# The enlarged card's sections (Education, Specialization, Interested In,
# Worked On...) are stacked one per line; its height is worked out from
# them (see open_height). Raise DETAIL_SLACK if the last line gets cut off.
DETAIL_GAP = 14      # space between two sections
DETAIL_HEAD = 132    # badge, name, title and the gaps around them
DETAIL_SLACK = 16
OPEN_HEIGHT = 412    # the enlarged card's height (photo 360 + padding);
                     # raise it if a long bio gets cut off at the bottom
# The window width minus everything beside the team cards (page padding,
# the docked sidebar, the page card's padding and the shadow room). Used to
# know how wide the row is while the card grows. If the grown card ends
# with a small jump, adjust this by the size of the jump.
ABOUT_SIDE_SPACE = 238

PHOTO_DIR = "about"   # inside the Images folder
_IMAGES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Images")


def _icon(name, fallback="CIRCLE"):
  return getattr(ft.Icons, name, getattr(ft.Icons, fallback))


# (group title, icon name, [(name, "Title · Focus"), ...])
TEAM = [
    ("Frontend", "PALETTE_ROUNDED", [
        ("Dave John T. Ferras",
         "Project Lead · Lead Frontend Developer, UI/UX Design & Integration"),
        ("Vensiel A. Rabaya",
         "Brand Identity Designer · Logo, App Icon & Visual Identity"),
        ("Dyanna Rose O. Laurencio",
         "Frontend Developer · Splash Screen Design & Animation"),
    ]),
    ("Backend", "MEMORY_ROUNDED", [
        ("Eleija A. Ganal",
         "Backend Lead · Sorting Algorithms & Queue Operations"),
        ("Alexa Thea S. Deleña",
         "Backend Developer · Linear Data Structures (Linked List & Stacks)"),
        ("Ralph Vincent F. Fuerzas",
         "Backend Developer · Graph & Tree Algorithms "
         "(Dijkstra's, Prim's, Kruskal's & Traversals)"),
    ]),
    ("QA", "VERIFIED_ROUNDED", [
        ("Drew Justin A. Bantan",
         "QA Lead · Functional Testing & Quality Control"),
        ("Rud Christian P. Tiu",
         "QA / QC Tester · Functional Testing & Quality Control"),
        ("Aron R. Jorda",
         "QA / QC Tester · Functional Testing & Quality Control"),
    ]),
    ("Documentation", "DESCRIPTION_ROUNDED", [
        ("Missie B. Tulo",
         "Documentation Lead · Research Paper & Project Documentation"),
    ]),
]

# Extra details shown on a member's card: "worked" (chips), "specialization"
# and "interests" (chips on the enlarged card). Optional: "short" (two lines
# on the small card; without it the specialization is shown), "bio" (a
# paragraph on the enlarged card) and "favorite" (their favorite topic).
MEMBER_INFO = {
    "Dave John T. Ferras": dict(
        worked=["Project lead", "UI/UX design", "Integration"],
        specialization=["Web Design", "Graphic Design", "Software Design",
                        "Prompt Engineering", "Test Engineering"],
        interests=["Video Games", "Sleeping"]),
    "Vensiel A. Rabaya": dict(
        worked=["Logo", "App icon", "Brand identity"],
        specialization=["Software Design", "Graphic Design"],
        interests=["Technology", "Programming", "Design",
                   "Career Development"]),
    "Dyanna Rose O. Laurencio": dict(
        worked=["Splash screen", "Animation"],
        specialization=["Software Design", "Graphic Design"],
        interests=["Computer Technology", "Arts"]),
    "Alexa Thea S. Deleña": dict(
        worked=["Linked List", "Stacks"],
        specialization=["Backend Development", "Software Design"],
        interests=["Cybersecurity", "Machine Learning",
                   "Electronic Components"]),
    "Ralph Vincent F. Fuerzas": dict(
        worked=["Dijkstra's", "Prim's", "Kruskal's", "Trees"],
        specialization=["Backend", "Logic", "Core Functionality", "Database",
                        "Artificial Intelligence"],
        interests=["Machine Learning", "Cybersecurity"]),
    "Eleija A. Ganal": dict(
        worked=["Backend lead", "Sorting", "Queues"],
        specialization=["Software Design", "Backend Development",
                        "Graphic Design"],
        interests=["Cybersecurity", "Vibe Coding", "Programming"]),
    "Missie B. Tulo": dict(
        worked=["Documentation lead", "Research paper"],
        specialization=["Technical Documentation"],
        interests=["Technology", "Software Design"]),
    "Rud Christian P. Tiu": dict(
        worked=["Testing", "Quality control"],
        specialization=["Software Design", "Graphic Design"],
        interests=["Programming", "Employment"]),
    "Aron R. Jorda": dict(
        worked=["Testing", "Quality control"],
        specialization=["Software Testing", "Hardware Testing"],
        interests=["Network Administration", "Sports", "Online Games",
                   "Computer Components"]),
    "Drew Justin A. Bantan": dict(
        worked=["QA lead", "Testing", "Quality control"],
        specialization=["Software Testing", "Hardware Testing"],
        interests=["Machine Learning", "Computer Components", "Sports",
                   "Online Games"]),
}
# The "N members" tag counts TEAM, so it stays right when the team changes.
FACTS[-1] = ("PEOPLE_ALT_ROUNDED",
             f"{sum(len(people) for _g, _i, people in TEAM)} members")

SHORT_PLACEHOLDER = "A short line about them is coming soon."
BIO_PLACEHOLDER = ("Their story is coming soon: what they worked on, what "
                   "they learned, and their favorite part of building "
                   "AlgoLens.")

FILTERS = ["All", "Adviser", "Frontend", "Backend", "QA", "Documentation"]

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
  """The photo file name for a person: full name without titles or middle
  initials ("Dave John T. Ferras" -> dave-john-ferras), so the photo files
  keep their names when initials are added."""
  words = [w for w in name.replace("'", "").split()
           if not (len(w) == 2 and w.endswith("."))      # middle initial
           and w.rstrip(".") not in ("Engr", "Dr", "Prof", "Mr", "Ms")]
  return "-".join(words).lower().replace(".", "")


def _plain(text):
  """The same text without accents: "deleña" -> "delena"."""
  return "".join(c for c in unicodedata.normalize("NFKD", text)
                 if not unicodedata.combining(c))


_PHOTO_EXTS = (".png", ".jpg", ".jpeg", ".webp")


def _photo_key(name):
  """A forgiving form of a file name, so small differences don't matter:
  capitals, accents (deleña = delena), spaces or underscores instead of
  dashes, and doubled extensions ("photo.png.png", which happens when
  Windows hides the extension while renaming)."""
  low = _plain(name).lower().strip()
  changed = True
  while changed:   # drop every image extension at the end
    changed = False
    for ext in _PHOTO_EXTS:
      if low.endswith(ext):
        low, changed = low[:-len(ext)], True
  return "-".join(low.replace("_", " ").replace("-", " ").split())


def _photo_src(base):
  """'about/<file>' (relative to Images) for the photo of `base`, or None."""
  folder = os.path.join(_IMAGES, PHOTO_DIR)
  try:
    names = sorted(os.listdir(folder))
  except OSError:
    return None
  want = _photo_key(base)
  for name in names:
    if (name.lower().endswith(_PHOTO_EXTS) and _photo_key(name) == want
        and os.path.isfile(os.path.join(folder, name))):
      return f"{PHOTO_DIR}/{name}"
  return None


def _cover_fit():
  fit = getattr(ft, "BoxFit", None) or getattr(ft, "ImageFit", None)
  return getattr(fit, "COVER", None) if fit else None


def _clip():
  clip = getattr(ft, "ClipBehavior", None)
  return getattr(clip, "ANTI_ALIAS", None) if clip else None


def _initials(name):
  words = [w for w in name.replace(".", "").split() if w[0].isupper()]
  words = [w for w in words if w not in ("Jr", "Sr", "II", "III", "Engr",
                                          "Dr", "Prof")]
  return (words[0][0] + words[-1][0]) if len(words) > 1 else name[:2].upper()


# Where a photo is cropped when it doesn't fit its box: -1 keeps the top
# (portraits: heads are never cut), 0 keeps the middle. The team photo sits a
# little below the top, so a wide, short banner shows faces, not bare wall.
TEAM_PHOTO_FOCUS = -0.3


def _photo(base, width, height, radius, initials=None, label=None,
           initials_size=28, focus=-1, zoom=1):
  """The photo `base` from Images/about, or a soft placeholder showing the
  person's initials (or a camera icon and `label`)."""
  src = _photo_src(base)
  box = ft.Container(width=width, height=height, border_radius=radius,
                     alignment=ft.Alignment(0, 0))
  if src:
    neo_ui.make_inset(box)   # the backdrop a cut-out photo stands on
    box.clip_behavior = _clip()
    if zoom != 1 and width and height:
      # a picture scaled up from its top middle, cropped by the box
      box.content = ft.Image(
          src=src, fit=_cover_fit(), width=width, height=height,
          scale=ft.Scale(zoom, alignment=ft.Alignment(0, -1)))
      box.alignment = None
      return box
    decoration = None
    try:
      # Fills the box and is cropped from the BOTTOM (aligned to the top),
      # so the head always shows.
      decoration = ft.DecorationImage(src=src, fit=_cover_fit(),
                                      alignment=ft.Alignment(0, focus))
    except Exception:
      pass   # older Flet without it
    if decoration is not None:
      box.image = decoration
    else:   # older Flet: a plain picture, cropped around its middle
      box.content = ft.Image(src=src, fit=_cover_fit(), width=width,
                             height=height)
      box.alignment = None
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
              _legal_link(),
          ],
          spacing=10,
          tight=True,
      ),
      padding=ft.Padding.symmetric(horizontal=28, vertical=24),
      radius=24,
      expand=3,
  )


# build_help_overlay puts its "open the Disclaimer & Privacy tab" function
# here (the About page is built first, so the link looks it up when clicked).
_HOOKS = {"legal": None, "tour": None}


def set_tour_hook(open_tour):
  """main.py: what Help's "Take the tour" button opens."""
  _HOOKS["tour"] = open_tour


def _legal_link():
  """A small text link that opens the Disclaimer & Privacy tab."""
  link = ft.Container(
      content=ft.Row(
          [ft.Icon(_icon("POLICY_ROUNDED", "INFO_OUTLINE"), size=16,
                   color=TEXT_MUTED),
           ft.Text("Disclaimer & Privacy", size=12.5, weight=ft.FontWeight.W_600,
                   color=TEXT_MUTED)],
          spacing=6, tight=True),
      padding=ft.Padding.symmetric(vertical=4),
      tooltip="Read the disclaimer and privacy notice",
  )

  async def on_click(e):
    if _HOOKS["legal"]:
      await _HOOKS["legal"]()

  link.on_click = on_click
  neo_ui.hand_cursor(link)
  return ft.Row([link])


def _adviser_card(on_meet_team):
  face = "adviser-avatar" if _photo_src("adviser-avatar") else "adviser"
  avatar = _photo(face, 76, 76, 38, initials=_initials(ADVISER_NAME),
                  initials_size=24)
  avatar.border = ft.Border.all(2, "#80FAF4EC")
  avatar.gradient = None
  avatar.bgcolor = ON_MAROON   # a cream circle on the maroon card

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
                     color=MAROON_INK),
             ft.Icon(_icon("ARROW_DOWNWARD_ROUNDED"), size=16,
                     color=MAROON_INK)],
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
                      short=(info.get("short")
                             or " · ".join(info.get("specialization", []))
                             or " · ".join(info.get("interests", []))
                             or SHORT_PLACEHOLDER),
                      bio=info.get("bio") or "",
                      specialization=info.get("specialization", []),
                      favorite=info.get("favorite", ""),
                      education=info.get("education", []),
                      teaches=info.get("teaches", []),
                      interests=info.get("interests", [])))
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
  async def on_click(e):
    await on_open(e)

  card.on_click = on_click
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
                              on_click=None)

  async def close_click(e):
    await on_close(e)

  close_btn.on_click = close_click
  def chip_section(title, items):
    return ft.Column([_small_caps(title, TEXT_MUTED),
                      ft.Row([_chip(w) for w in items], wrap=True,
                             spacing=8, run_spacing=8)],
                     spacing=8, tight=True)

  # Professional background (each part only when filled in)
  details = []
  if m["education"]:
    details.append(ft.Column(
        [_small_caps("EDUCATION", TEXT_MUTED)]
        + [ft.Row([ft.Icon(_icon("SCHOOL_ROUNDED"), size=15,
                           color=CARD_ICON_COLOR),
                   ft.Text(d, size=13.5, weight=ft.FontWeight.W_600,
                           color=TEXT_PRIMARY)],
                  spacing=8, tight=True) for d in m["education"]],
        spacing=6, tight=True))
  if m["teaches"]:
    details.append(chip_section("TEACHES", m["teaches"]))
  if m["specialization"]:
    details.append(chip_section("SPECIALIZATION", m["specialization"]))
  if m["interests"]:
    details.append(chip_section("INTERESTED IN", m["interests"]))
  details.append(chip_section("WORKED ON", m["worked"]))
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
          # the bio, or the "coming soon" note while there's nothing else
          ft.Text(m["bio"] or ("" if (m["education"] or m["specialization"])
                               else BIO_PLACEHOLDER),
                  size=14, color=TEXT_PRIMARY,
                  visible=bool(m["bio"] or not (m["education"]
                                                or m["specialization"]))),
          ft.Container(height=4),
          # one section per line, all lined up on the left
          ft.Column(details, spacing=DETAIL_GAP, tight=True,
                    horizontal_alignment=ft.CrossAxisAlignment.START),
      ],
      spacing=8,
      tight=True,
      expand=True,
  )
  card = ft.Container(
      content=ft.Row(
          [_photo(m["photo"], *BIG_PORTRAIT, 22,
                  initials=_initials(m["name"]), label="Photo",
                  initials_size=56, zoom=BIG_ZOOM.get(m["photo"], 1)),
           text],
          spacing=28,
          vertical_alignment=ft.CrossAxisAlignment.START,
      ),
      padding=24,
      border_radius=26,
      opacity=1,
      animate_opacity=ft.Animation(GROW_MS, PANEL_CURVE),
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
  moved, so the dark-mode switch reaches all of them.

  Clicking a card makes the card itself grow to the full row width (see the
  steps in open_card / close_card)."""
  style = style or TEAM_LAYOUT
  groups = style == "groups"
  columns = TALL_COLUMNS if groups else 2
  small_h = TALL_CARD_HEIGHT if groups else CARD_HEIGHT
  members = _members()
  state = {"filter": "All", "open": None, "busy": False, "row_w": None}

  count = ft.Text("", size=13, color=TEXT_MUTED)
  grid = ft.Column(spacing=26 if groups else 0)
  parked = ft.Column(visible=False)   # whatever is not on screen right now
  grow = ft.Animation(GROW_MS, PANEL_CURVE)
  slide = ft.Animation(ROW_MS, PANEL_CURVE)

  for i, m in enumerate(members):
    make_small = _tall_card if groups else _small_card
    small = make_small(m, lambda e=None, i=i: toggle(i, e))
    big = _big_card(m, lambda e=None, i=i: toggle(i, e))
    small.animate_opacity = slide
    big.animate_opacity = grow
    m["small"], m["big"] = small, big
    # While a card is open it lives in a "holder": the small card and the
    # enlarged card stacked, cross-fading while the holder grows.
    m["small_box"] = ft.Container(left=0, top=0, height=small_h,
                                  animate_opacity=grow)
    m["big_box"] = ft.Container(content=big, left=0, top=0)
    m["holder"] = ft.Container(
        content=ft.Stack([m["small_box"], m["big_box"]]),
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        animate=grow,
    )

  headers = {}
  for title, icon, people in _team_groups():
    headers[title] = _group_header(title, icon, len(people))

  # ------------------------------------------------------------- layout
  def plain_row(chunk):
    cells = [m["small"] for m in chunk]
    for m in chunk:
      m["small"].expand = True
      m["small"].opacity = 1
    cells += [ft.Container(expand=True) for _ in range(columns - len(cells))]
    return ft.Container(
        content=ft.Row(cells, spacing=GRID_GAP,
                       vertical_alignment=ft.CrossAxisAlignment.START),
        padding=ft.Padding.only(bottom=GRID_GAP))

  def chunks(group_members):
    return [group_members[r:r + columns]
            for r in range(0, len(group_members), columns)]

  def shown_members():
    return [m for m in members if state["filter"] in ("All", m["group"])]

  def layout(special=None):
    """Lay the cards out. `special` replaces the open card's row with other
    controls (the rows used while it grows, shrinks or stays open)."""
    shown = shown_members()
    students = sum(len(people) for _g, _i, people in TEAM)
    if state["filter"] == "All":
      count.value = f"Adviser and {students} members"
    elif state["filter"] == "Adviser":
      count.value = ADVISER_TITLE
    else:
      count.value = f'{len(shown)} in {state["filter"]}'

    def rows_for(group_members):
      out = []
      for chunk in chunks(group_members):
        if special and state["open"] in chunk:
          out += special
        else:
          out.append(plain_row(chunk))
      return out

    if groups:
      blocks = []
      for title, _icon_name, _people in _team_groups():
        in_group = [m for m in shown if m["group"] == title]
        if in_group:
          blocks.append(ft.Column(
              [ft.Container(content=headers[title],
                            padding=ft.Padding.only(bottom=14))]
              + rows_for(in_group), spacing=0))
      grid.controls = blocks
    else:
      grid.controls = rows_for(shown)
    open_m = state["open"] if special else None
    # The open card's small version, while it isn't inside its holder,
    # waits here too (so a dark-mode switch still reaches it).
    resting = ([open_m["small"]] if open_m is not None
               and open_m["small_box"].content is not open_m["small"] else [])
    parked.controls = (
        [m["small"] for m in members if m not in shown] + resting
        + [m["holder"] for m in members if m is not open_m]
        + [h for t, h in headers.items()
           if not (groups and any(m["group"] == t for m in shown))])

  def update():
    neo_ui._safe_update(section)

  # ------------------------------------------------------ the grow steps
  def row_width(e):
    """How wide a row of cards is, in pixels (see ABOUT_SIDE_SPACE)."""
    page = getattr(e, "page", None) if e is not None else None
    width = getattr(page, "width", None)
    if not isinstance(width, (int, float)) or width <= 0:
      width = state["row_w"] or 1150
      return width if state["row_w"] else width - ABOUT_SIDE_SPACE
    return max(320, width - ABOUT_SIDE_SPACE)

  def row_of(m):
    for chunk in chunks([x for x in shown_members()
                         if x["group"] == m["group"] or not groups]):
      if m in chunk:
        return chunk
    return [m]

  def slot(card, width, gap_left):
    """A neighbour inside the growing row. Its width can shrink to 0 while
    the card keeps its own size and is simply covered (clipped)."""
    card.expand = None
    card.opacity = 1
    inner = ft.Container(content=card, width=width,
                         padding=ft.Padding.only(left=GRID_GAP) if gap_left
                         else ft.Padding.only(right=GRID_GAP))
    return ft.Container(
        content=ft.Row([inner], spacing=0, scroll=ft.ScrollMode.HIDDEN),
        width=width, height=small_h,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        animate=grow, animate_opacity=grow)

  def growing_row(m, row_w):
    """[left neighbours] [holder] [right neighbours] in one row that can't
    wrap (the right ones are pushed past the edge and hidden)."""
    chunk = row_of(m)
    cell = (row_w - GRID_GAP * (columns - 1)) / columns
    at = chunk.index(m)
    lefts = [slot(x["small"], cell + GRID_GAP, False) for x in chunk[:at]]
    rights = [slot(x["small"], cell + GRID_GAP, True) for x in chunk[at + 1:]]
    row = ft.Container(
        content=ft.Row(lefts + [m["holder"]] + rights, spacing=0,
                       scroll=ft.ScrollMode.HIDDEN,
                       vertical_alignment=ft.CrossAxisAlignment.START),
        padding=ft.Padding.only(bottom=GRID_GAP),
        clip_behavior=ft.ClipBehavior.HARD_EDGE)
    return row, lefts, cell

  def moved_row(m, open_):
    """The new row under the open card holding its old neighbours."""
    others = [x for x in row_of(m) if x is not m]
    cells = []
    for x in others:
      x["small"].expand = True
      cells.append(x["small"])
    cells += [ft.Container(expand=True) for _ in range(columns - len(cells))]
    return ft.Container(
        content=ft.Row(cells, spacing=GRID_GAP,
                       vertical_alignment=ft.CrossAxisAlignment.START),
        # no neighbours (a group with one card): the row stays shut
        height=(small_h + GRID_GAP) if open_ and others else 0,
        padding=ft.Padding.only(bottom=GRID_GAP) if others else None,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        animate=slide), others

  def open_height(m, row_w):
    """The enlarged card's height: the photo's height, or more when its
    stacked sections need it. Chip rows that won't fit the text column's
    width are counted as two (or more) lines."""
    text_w = max(200, row_w - BIG_PORTRAIT[0] - 28 - 48 - 60)

    def chip_lines(items):
      width = sum(len(t) * 7.2 + 32 for t in items)
      return max(1, math.ceil(width / text_w))

    height = DETAIL_HEAD + DETAIL_SLACK + 48   # 48: the card's padding
    if m["bio"] or not (m["education"] or m["specialization"]):
      height += 22 * max(1, math.ceil(len(m["bio"] or BIO_PLACEHOLDER) * 7.4
                                      / text_w)) + 8
    sections = 0
    if m["education"]:
      height += 15 + 6 + 22 * len(m["education"]); sections += 1
    for key in ("teaches", "specialization", "interests", "worked"):
      if m[key]:
        height += 15 + 8 + 38 * chip_lines(m[key]); sections += 1
    if m["favorite"]:
      height += 15 + 8 + 20; sections += 1
    height += DETAIL_GAP * max(0, sections - 1)
    return max(OPEN_HEIGHT, round(height))

  def holder_start(m, cell):
    """The holder at the small card's size, showing the small card."""
    small = m["small"]
    small.expand = None
    small.opacity = 1
    m["small_box"].content = small
    m["small_box"].width = cell
    m["small_box"].opacity = 1
    m["big"].opacity = 0
    m["holder"].width, m["holder"].height = cell, small_h

  async def open_card(m, e):
    row_w = row_width(e)
    state["row_w"] = row_w
    state["open"] = m
    row, lefts, cell = growing_row(m, row_w)
    m["big_box"].width, m["big_box"].right = row_w, None
    holder_start(m, cell)
    below, others = moved_row(m, False)
    layout([row, below])
    update()
    await asyncio.sleep(0.03)
    # 1) the card grows to the full width; the left neighbours squeeze
    #    away, the right ones are pushed out; small -> enlarged cross-fade
    for s in lefts:
      s.width, s.opacity = 0, 0
    m["holder"].width, m["holder"].height = row_w, open_height(m, row_w)
    m["small_box"].opacity = 0
    m["big"].opacity = 1
    update()
    await asyncio.sleep(GROW_MS / 1000)
    # 2) the neighbours slide into a new row that opens below
    if others:
      row.content.controls = [m["holder"]]
      below, others = moved_row(m, False)
      for x in others:
        x["small"].opacity = 0
      layout([row, below])
      update()
      await asyncio.sleep(0.03)
      below.height = small_h + GRID_GAP
      for x in others:
        x["small"].opacity = 1
      update()
      await asyncio.sleep(ROW_MS / 1000)
    # 3) settle: the open card now simply fills its row (and follows the
    #    window if it is resized)
    m["small_box"].content = None
    m["holder"].width = None
    m["holder"].expand = True
    m["big_box"].width, m["big_box"].right = None, 0
    final_row = ft.Container(content=ft.Row([m["holder"]]),
                             padding=ft.Padding.only(bottom=GRID_GAP))
    below, _ = moved_row(m, True)
    layout([final_row, below])
    update()

  async def close_card(m, e):
    row_w = row_width(e)
    # 1) the row of neighbours slides shut
    final_row = ft.Container(content=ft.Row([m["holder"]]),
                             padding=ft.Padding.only(bottom=GRID_GAP))
    below, others = moved_row(m, True)
    layout([final_row, below])
    update()
    await asyncio.sleep(0.03)
    below.height = 0
    for x in others:
      x["small"].opacity = 0
    update()
    await asyncio.sleep(ROW_MS / 1000)
    # 2) the card shrinks back to its place; the neighbours come back
    m["holder"].expand = None
    row, lefts, cell = growing_row(m, row_w)
    m["big_box"].width, m["big_box"].right = row_w, None
    m["holder"].width, m["holder"].height = row_w, open_height(m, row_w)
    m["small"].expand = None
    m["small_box"].content = m["small"]
    m["small_box"].width = cell
    for s in lefts:
      s.width, s.opacity = 0, 0
    layout([row, ft.Container(height=0)])
    update()
    await asyncio.sleep(0.03)
    for s in lefts:
      s.width, s.opacity = cell + GRID_GAP, 1
    m["holder"].width, m["holder"].height = cell, small_h
    m["small_box"].opacity = 1
    m["big"].opacity = 0
    update()
    await asyncio.sleep(GROW_MS / 1000)
    # 3) back to the plain rows
    m["small_box"].content = None
    state["open"] = None
    layout()
    update()

  async def toggle(i, e=None):
    """Open this card; a second click (or x) closes it. Opening another
    card closes the open one first."""
    if state["busy"]:
      return   # an animation is still running
    state["busy"] = True
    try:
      m = members[i]
      old = state["open"]
      if old is not None:
        await close_card(old, e)
      if old is not m:
        await open_card(m, e)
    finally:
      state["busy"] = False

  def on_filter(name):
    if state["busy"]:
      return   # a card is still growing / shrinking
    m = state["open"]
    if m is not None:   # an open card goes back to normal at once
      m["small_box"].content = None
      m["holder"].expand = None
      m["big"].opacity = 0
    state["filter"] = name
    state["open"] = None
    layout()
    neo_ui._safe_update(section)

  chips, _get = neo_ui.neo_chip_group(FILTERS, "All", on_filter)
  filters = neo_ui.segmented(chips)

  header = ft.Row(
      [
          # (the "Adviser and 10 members" count was removed from here)
          ft.Text("Meet the Team", size=24, weight=ft.FontWeight.W_800,
                  color=TEXT_PRIMARY),
          filters,
      ],
      # No wrap: a wrapping row only takes the width of its contents, so the
      # filters sat right after the title. A plain row spans the full width
      # and SPACE_BETWEEN pushes the filters to the right edge.
      alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
      vertical_alignment=ft.CrossAxisAlignment.CENTER,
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
  photo = _photo("team", None, None, 26, focus=TEAM_PHOTO_FOCUS,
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
  `await show()` / `await hide()` open or close it. The card has two tabs:
  Help & shortcuts, and Disclaimer & Privacy (`await show("legal")`)."""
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

  async def on_tour(e):
    await hide()
    if _HOOKS["tour"]:
      _HOOKS["tour"]()

  tour_btn = neo_ui.neo_button("Take the tour", _icon("EXPLORE_ROUNDED"),
                               on_click=on_tour,
                               tooltip="A one-minute walkthrough of AlgoLens")

  help_body = ft.Column(
      [
          ft.Row([ft.Text("New here? A one-minute walkthrough shows you "
                          "around.", size=13, color=TEXT_PRIMARY,
                          expand=True), tour_btn],
                 vertical_alignment=ft.CrossAxisAlignment.CENTER),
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
  )
  legal_body = ft.Column(
      [
          section("DISCLAIMER"),
          ft.Column([ft.Text(p, size=13, color=TEXT_PRIMARY)
                     for p in DISCLAIMER], spacing=8, tight=True),
          ft.Divider(height=8, color=DIVIDER),
          section("PRIVACY"),
          ft.Column([tip_row(i, t) for i, t in PRIVACY], spacing=10,
                    tight=True),
      ],
      spacing=12,
      tight=True,
      visible=False,
  )
  title = ft.Text("Help & shortcuts", size=20, weight=ft.FontWeight.BOLD,
                  color=TEXT_PRIMARY)
  TABS = {"Help": ("help", "Help & shortcuts"),
          "Disclaimer & Privacy": ("legal", "Disclaimer & Privacy")}

  def show_tab(name):
    key = "legal" if name in ("legal", "Disclaimer & Privacy") else "help"
    help_body.visible = key == "help"
    legal_body.visible = key == "legal"
    title.value = TABS["Disclaimer & Privacy" if key == "legal" else "Help"][1]

  tab_row, _get_tab = neo_ui.neo_chip_group(
      list(TABS), "Help", lambda name: (show_tab(name), safe_update()))
  tabs = neo_ui.segmented(tab_row, small=True)

  def select_tab(name):
    """Select a tab and its chip (like clicking it)."""
    for chip in tab_row.controls:
      if neo_ui.inner_content(chip).value == name:
        chip.on_click(None)
        return

  card = neo_card(
      neo_ui.with_close_button(ft.Column(   # (the button isn't clipped)
          [
              ft.Row(
                  [
                      ft.Column(
                          [
                              title,
                              ft.Text(f"{APP_NAME} {APP_VERSION}", size=12,
                                      color=TEXT_MUTED),
                          ],
                          spacing=0,
                          tight=True,
                          expand=True,
                      ),
                      ft.Container(width=neo_ui.CLOSE_ROOM),
                  ],
                  vertical_alignment=ft.CrossAxisAlignment.START,
              ),
              ft.Row([tabs]),
              ft.Divider(height=8, color=DIVIDER),
              help_body,
              legal_body,
          ],
          spacing=12,
          tight=True,
          scroll=ft.ScrollMode.AUTO,
      ), close_btn),
      padding=26,
      radius=22,
      width=560,
  )
  card.on_click = lambda e: None  # clicks on the card don't close it
  card.shadow = neo_ui.floating_shadow()   # no glowing rim on the dim page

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

  async def show(tab="help"):
    select_tab("Disclaimer & Privacy" if tab == "legal" else "Help")
    if state["open"]:
      safe_update()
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
  _HOOKS["legal"] = lambda: show("legal")   # the About card's link
  return overlay, show, hide, lambda: state["open"]