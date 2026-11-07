"""Every shared color of AlgoLens, in one place.

    LIGHT / DARK     the two themes, by role (see below). theme.py switches
                     between them; neo_ui starts out with LIGHT.
    STATE_COLORS     the pastel colors of bars, nodes and items while an
                     algorithm runs (the same in both themes)
    fixed colors     colors that look the same in both themes (below)

How dark mode works (theme.py): every control is built with the LIGHT
colors, and switching themes swaps each LIGHT value for the DARK value of
the same role. That means a color is recolored if, and only if, its value
equals one of the roles below. The fixed colors at the bottom are chosen so
that the ones meant to stay put never equal a role (see MAROON_FIXED).

Roles:
    BASE            page and card background
    SHADOW_DARK     the shadow on the bottom-right of raised items
    SHADOW_LIGHT    the highlight on the top-left of raised items
    TEXT_PRIMARY    main text            TEXT_MUTED   secondary text
    DIVIDER         thin lines           PRESSED_TEXT text of selected items
    NAV_ICON        sidebar icons        CARD_ICON    Home card icons
    INSET_A/B       pressed-in fill (dark corner / light corner)
    INSET_BORDER    pressed-in outline
    HIGHLIGHT       the active line in the live code panel
    ACCENT          play button, sliders and other highlighted controls
"""

# The sidebar maroon. As a background (sidebar, hero banner, Play button)
# it is the same in both themes. As text or an icon it is PRESSED_TEXT /
# CARD_ICON, which dark mode turns into a brighter red.
MAROON = "#801414"

LIGHT = dict(
    BASE="#EFE9E0",          # a step below white so the white highlight shows
    SHADOW_DARK="#CDC1AF",
    SHADOW_LIGHT="#FDFCFA",  # white toned down 15% toward the page color
    TEXT_PRIMARY="#3A3430",
    TEXT_MUTED="#655B52",    # dark enough to read on the pressed-in fill
    DIVIDER="#DED4C6",
    PRESSED_TEXT=MAROON,
    NAV_ICON="#5A524C",
    CARD_ICON=MAROON,
    INSET_A="#E2D9CB",
    INSET_B="#F7F2EA",
    INSET_BORDER="#DCD2C3",
    HIGHLIGHT="#EBD6CF",
    ACCENT=MAROON,
)

# Dark mode is based on VS Code's default dark theme ("Dark Modern"): its
# neutral greys, text colors and borders, so long sessions are easy on the
# eyes. The maroon brand color stays for the sidebar, banner and Play
# button; red text uses VS Code's soft error red instead of a harsh red.
DARK = dict(
    BASE="#1F1F1F",          # VS Code: editor background
    SHADOW_DARK="#121212",
    SHADOW_LIGHT="#2C2C2C",
    TEXT_PRIMARY="#CCCCCC",  # VS Code: foreground
    TEXT_MUTED="#9D9D9D",    # VS Code: description text
    DIVIDER="#3C3C3C",       # VS Code: input / widget border
    # Red text and icons (selected chips, highlighted code, complexity
    # values, job titles, card icons...): VS Code's error red, a soft coral
    # that reads well on dark grey without glaring.
    PRESSED_TEXT="#F48771",
    NAV_ICON="#C4C4C4",
    CARD_ICON="#F48771",     # Home/About icons (same red as the text)
    INSET_A="#181818",       # VS Code: side bar background
    INSET_B="#262626",
    INSET_BORDER="#2B2B2B",  # VS Code: panel / side bar border
    HIGHLIGHT="#37373D",     # VS Code: selected list row (active code line)
    ACCENT=MAROON,           # play, sliders, hero: the sidebar maroon
)

# Colors for visualization states (soft pastels that suit neomorphism).
STATE_COLORS = {
    "default": "#B8C7E0",
    "comparing": "#F2C879",
    "swapping": "#F09A9A",
    "sorted": "#8FD6B0",
    "pivot": "#B79BE6",
    "active": "#7C9FE8",
}

# ---------------------------------------------------------------------
# Fixed colors: the same in light and dark mode
# ---------------------------------------------------------------------
# Maroon text that must STAY maroon in dark mode (on a cream button or the
# active sidebar tile). One step off MAROON on purpose: MAROON as text is
# a theme role, so dark mode would turn it bright red.
MAROON_FIXED = "#811414"
CREAM_ON_MAROON = "#FAF4EC"   # text on maroon (hero banner, adviser card)
RAIL_CREAM = "#F3ECE3"        # sidebar icons/labels, and the active tile

# Bars, nodes and items are pastel in both themes, so what is drawn on
# them stays dark.
INK_ON_PASTEL = "#2B2622"     # numbers and names on bars / nodes / items
PASTEL_EDGE = "#4A443F"       # outline of nodes and items
LINE_GREY = "#9A9088"         # tree / graph edges: readable on both pages
# Pointer variables (i, j, prev, current...): one purple can't read well on
# both the cream and the near-black stage, so each theme has its own (both
# about 5:1 or better). Text in these colors follows the theme switch.
POINTER = {"light": "#6A44B5", "dark": "#B9A2EE"}
