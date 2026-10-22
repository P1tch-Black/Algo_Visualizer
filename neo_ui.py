"""Reusable neomorphic building blocks for the DSA Visualizer UI.

Everything here is a plain function that returns Flet controls, so your
classmates can import it and plug their logic into the layout:

    from neo_ui import build_view, STATE_COLORS
    column, handles = build_view("Stack Visualizer", "LIFO", "placeholder",
                                 actions=[("Push", ft.Icons.ADD_ROUNDED)])
    handles["buttons"]["Push"].on_click = my_push_function
    handles["viz_area"].content = my_drawing
"""

import flet as ft

# ---------------------------------------------------------
# Palette
# ---------------------------------------------------------
BASE = "#FAF7F2"
SHADOW_DARK = "#D5CCBF"
SHADOW_LIGHT = "#FFFFFF"
TEXT_PRIMARY = "#3A3430"
TEXT_MUTED = "#7A7068"
DIVIDER = "#E6DFD4"
ACCENT = "#4C7BD9"
PRESSED_TEXT = "#5C0C20"  # text/icon color for pressed-in items
NAV_ICON = "#5A524C"                      # sidebar icon color (unselected)
INSET_GRADIENT = ["#EBE4D8", "#FDFBF8"]   # pressed-in fill
INSET_BORDER = "#E2DACD"                  # pressed-in outline

# Colors for visualization states (soft pastels that suit neomorphism).
STATE_COLORS = {
    "default": "#B8C7E0",
    "comparing": "#F2C879",
    "swapping": "#F09A9A",
    "sorted": "#8FD6B0",
    "pivot": "#B79BE6",
    "active": "#7C9FE8",
}


# ---------------------------------------------------------
# Core surface styles (raised vs. pressed-in)
# ---------------------------------------------------------
def raised_shadow(distance=6, blur=12):
  return [
      ft.BoxShadow(
          blur_radius=blur,
          spread_radius=1,
          color=SHADOW_DARK,
          offset=ft.Offset(distance, distance),
      ),
      ft.BoxShadow(
          blur_radius=blur,
          spread_radius=1,
          color=SHADOW_LIGHT,
          offset=ft.Offset(-distance, -distance),
      ),
  ]


def make_raised(c, distance=6, blur=12):
  """Style a container as a surface that sticks out of the background."""
  c.gradient = None
  c.bgcolor = BASE
  c.border = None
  c.shadow = raised_shadow(distance, blur)


def make_inset(c):
  """Style a container as a recessed surface (Flet has no inner shadow, so
  this fakes it with a dark-to-light gradient and a thin border)."""
  c.bgcolor = None
  c.gradient = ft.LinearGradient(
      begin=ft.Alignment(-1, -1),
      end=ft.Alignment(1, 1),
      #colors=["#EBE4D8", "#FDFBF8"],
      colors=INSET_GRADIENT,
  )
  #c.border = ft.Border.all(1, "#E2DACD")
  c.border = ft.Border.all(1, INSET_BORDER)
  c.shadow = None


def _is_hover(e):
  hovered = getattr(e, "hovered", None)
  if hovered is not None:
    return bool(hovered)
  return str(e.data).lower() == "true"


# ---------------------------------------------------------
# Containers
# ---------------------------------------------------------
def neo_card(content, padding=20, radius=20, **kwargs):
  card = ft.Container(
      content=content, padding=padding, border_radius=radius, **kwargs
  )
  make_raised(card)
  return card


def neo_inset(content, padding=20, radius=16, **kwargs):
  box = ft.Container(
      content=content, padding=padding, border_radius=radius, **kwargs
  )
  make_inset(box)
  return box


# ---------------------------------------------------------
# Buttons
# ---------------------------------------------------------
def neo_button(text, icon=None, on_click=None, accent=False, width=None):
  fg = "#FFFFFF" if accent else TEXT_PRIMARY
  items = []
  if icon:
    items.append(ft.Icon(icon, size=18, color=fg))
  items.append(
      ft.Text(text, size=14, weight=ft.FontWeight.W_500, color=fg)
  )

  btn = ft.Container(
      content=ft.Row(
          items,
          tight=True,
          spacing=8,
          alignment=ft.MainAxisAlignment.CENTER,
      ),
      padding=ft.Padding.symmetric(vertical=10, horizontal=18),
      border_radius=12,
      ink=True,
      width=width,
      on_click=on_click,
  )
  make_raised(btn, 5, 10)
  if accent:
    btn.bgcolor = ACCENT

  def on_hover(e):
    if _is_hover(e):
      e.control.shadow = raised_shadow(7, 14)
    else:
      e.control.shadow = raised_shadow(5, 10)
    e.control.update()

  btn.on_hover = on_hover
  return btn


def neo_icon_button(icon, tooltip=None, on_click=None, accent=False, size=44):
  fg = "#FFFFFF" if accent else TEXT_PRIMARY
  btn = ft.Container(
      content=ft.Icon(icon, size=22, color=fg),
      width=size,
      height=size,
      border_radius=size / 2,
      alignment=ft.Alignment(0, 0),
      ink=True,
      tooltip=tooltip,
      on_click=on_click,
  )
  make_raised(btn, 4, 8)
  if accent:
    btn.bgcolor = ACCENT

  def on_hover(e):
    e.control.shadow = (
        raised_shadow(6, 12) if _is_hover(e) else raised_shadow(4, 8)
    )
    e.control.update()

  btn.on_hover = on_hover
  return btn


# ---------------------------------------------------------
# Sidebar navigation item
# ---------------------------------------------------------
def neo_nav_item(title, icon, on_click):
  item = ft.Container(
      content=ft.Row(
          [
              ft.Icon(icon, color=NAV_ICON, size=20),
              ft.Text(
                  title,
                  size=15,
                  weight=ft.FontWeight.W_500,
                  color=TEXT_PRIMARY,
              ),
          ],
          alignment=ft.MainAxisAlignment.START,
          spacing=12,
      ),
      padding=ft.Padding.symmetric(vertical=12, horizontal=15),
      border_radius=12,
      ink=True,
      on_click=on_click,
  )
  make_raised(item, 5, 10)
  return item


def set_nav_active(item, active):
  """Active items look pressed in; inactive ones stick out."""
  icon, text = item.content.controls
  if active:
    make_inset(item)
    icon.color = PRESSED_TEXT
    text.color = PRESSED_TEXT
  else:
    make_raised(item, 5, 10)
    icon.color = "#5A524C"
    text.color = TEXT_PRIMARY


# ---------------------------------------------------------
# Header bar
# ---------------------------------------------------------
HEADER_COLOR = "#FAF7F2"
HEADER_TEXT = "#FAF7F2"
HEADER_SUBTEXT = "#E8C9C9"


def neo_header(title, subtitle, logo, on_logo_click, logo_size=56):
  """Top header bar. `logo` is any control (an Icon now, an Image later).
  Clicking the logo button calls on_logo_click.
  Returns (header, logo_button)."""
  logo_btn = ft.Container(
      content=logo,
      width=logo_size,
      height=logo_size,
      border_radius=14,
      alignment=ft.Alignment(0, 0),
      bgcolor=None,  # no square behind the logo
      ink=True,
      tooltip="Show / hide menu",
      on_click=on_logo_click,
  )

  def on_hover(e):
    # faint highlight only while hovering (remove this function and the
    # `logo_btn.on_hover = on_hover` line below for no hover effect)
    #e.control.bgcolor = "#D5CCBF" if _is_hover(e) else None
    e.control.update()

  logo_btn.on_hover = on_hover

  header = ft.Container(
      content=ft.Row(
          [
              logo_btn,
              ft.Column(
                  [
                      ft.Text(
                          title,
                          size=20,
                          weight=ft.FontWeight.BOLD,
                          color=HEADER_TEXT,
                      ),
                      ft.Text(subtitle, size=12, color=HEADER_SUBTEXT),
                  ],
                  spacing=0,
                  tight=True,
              ),
          ],
          spacing=16,
          vertical_alignment=ft.CrossAxisAlignment.CENTER,
      ),
      padding=ft.Padding.symmetric(horizontal=18, vertical=10),
      border_radius=20,
  )
  #make_raised(header, 5, 10)
  header.bgcolor = HEADER_COLOR
  return header, logo_btn


# ---------------------------------------------------------
# Inputs
# ---------------------------------------------------------
def neo_text_field(hint, width=170):
  """Returns (box, field). Read the value from field.value."""
  field = ft.TextField(
      hint_text=hint,
      border=ft.InputBorder.NONE,
      bgcolor=ft.Colors.TRANSPARENT,
      text_size=14,
      color=TEXT_PRIMARY,
      hint_style=ft.TextStyle(color=TEXT_MUTED, size=13),
      content_padding=ft.Padding.symmetric(horizontal=14, vertical=10),
      dense=True,
      width=width,
  )
  box = ft.Container(content=field, border_radius=12)
  make_inset(box)
  return box, field


def neo_slider(min_value, max_value, value, width=170, on_change=None):
  """Returns (box, slider). Read the value from slider.value."""
  slider = ft.Slider(
      min=min_value,
      max=max_value,
      value=value,
      active_color=ACCENT,
      inactive_color=DIVIDER,
      thumb_color=ACCENT,
      width=width,
      on_change=on_change,
  )
  box = ft.Container(
      content=slider,
      padding=ft.Padding.symmetric(horizontal=12, vertical=2),
      border_radius=20,
  )
  make_inset(box)
  return box, slider


def neo_chip_group(options, selected=None, on_change=None):
  """A row of selectable chips (used for the algorithm picker).
  Returns (row, get_value)."""
  state = {"value": selected or options[0]}
  chips = {}

  def refresh():
    for name, chip in chips.items():
      label = chip.content
      if name == state["value"]:
        make_inset(chip)
        label.color = PRESSED_TEXT
        label.weight = ft.FontWeight.W_700
      else:
        make_raised(chip, 4, 8)
        label.color = TEXT_PRIMARY
        label.weight = ft.FontWeight.W_500

  def make_click(name):
    def handler(e):
      state["value"] = name
      refresh()
      for chip in chips.values():
        chip.update()
      if on_change:
        on_change(name)

    return handler

  for name in options:
    chip = ft.Container(
        content=ft.Text(name, size=13, weight=ft.FontWeight.W_500),
        padding=ft.Padding.symmetric(vertical=8, horizontal=16),
        border_radius=20,
        ink=True,
        on_click=make_click(name),
    )
    chips[name] = chip

  refresh()
  row = ft.Row(
      list(chips.values()), wrap=True, spacing=12, run_spacing=12
  )
  return row, lambda: state["value"]


# ---------------------------------------------------------
# Standard layout for every algorithm page
# ---------------------------------------------------------
def build_view(
    title,
    subtitle,
    placeholder,
    algorithms=None,
    actions=None,
    input_hint="Value",
    playback=True,
    legend=None,
    on_algorithm_change=None,
):
  """Builds one algorithm page. Returns (column, handles).

  handles["viz_area"]       the recessed canvas: set .content to draw
  handles["value_field"]    the text input
  handles["buttons"]        dict: action label -> button (set .on_click)
  handles["get_algorithm"]  function returning the selected algorithm
  handles["playback"]       dict: play / pause / step / reset buttons
  handles["speed_slider"]   the speed slider
  """
  handles = {}

  items = [
      ft.Column(
          [
              ft.Text(
                  title, size=24, weight=ft.FontWeight.BOLD,
                  color=TEXT_PRIMARY,
              ),
              ft.Text(subtitle, size=14, color=TEXT_MUTED),
          ],
          spacing=4,
      ),
      ft.Divider(height=10, color=DIVIDER),
  ]

  # Algorithm picker
  if algorithms:
    algo_row, get_algorithm = neo_chip_group(
        algorithms, on_change=on_algorithm_change
    )
    handles["get_algorithm"] = get_algorithm
    items.append(algo_row)

  # Input + action buttons
  if actions:
    value_box, value_field = neo_text_field(input_hint, width=190)
    handles["value_field"] = value_field
    buttons = {}
    controls = [value_box]
    for label, icon in actions:
      buttons[label] = neo_button(label, icon)
      controls.append(buttons[label])
    handles["buttons"] = buttons
    items.append(
        ft.Row(
            controls,
            wrap=True,
            spacing=14,
            run_spacing=14,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
    )

  # Color legend for visualization states
  if legend:
    legend_items = []
    for key in legend:
      legend_items.append(
          ft.Row(
              [
                  ft.Container(
                      width=12,
                      height=12,
                      border_radius=6,
                      bgcolor=STATE_COLORS[key],
                  ),
                  ft.Text(key.capitalize(), size=12, color=TEXT_MUTED),
              ],
              spacing=6,
              tight=True,
          )
      )
    items.append(
        ft.Row(legend_items, spacing=18, alignment=ft.MainAxisAlignment.END)
    )

  # Visualization canvas (recessed)
  viz_area = neo_inset(
      ft.Text(placeholder, color=TEXT_MUTED),
      expand=True,
      alignment=ft.Alignment(0, 0),
  )
  handles["viz_area"] = viz_area
  items.append(viz_area)

  # Playback bar
  if playback:
    play = neo_icon_button(
        ft.Icons.PLAY_ARROW_ROUNDED, "Play", accent=True
    )
    pause = neo_icon_button(ft.Icons.PAUSE_ROUNDED, "Pause")
    step = neo_icon_button(ft.Icons.SKIP_NEXT_ROUNDED, "Step")
    reset = neo_icon_button(ft.Icons.REPLAY_ROUNDED, "Reset")
    speed_box, speed_slider = neo_slider(1, 10, 5, width=160)
    handles["playback"] = {
        "play": play,
        "pause": pause,
        "step": step,
        "reset": reset,
    }
    handles["speed_slider"] = speed_slider
    items.append(
        neo_card(
            ft.Row(
                [
                    play,
                    pause,
                    step,
                    reset,
                    ft.Container(expand=True),
                    ft.Text("Speed", size=13, color=TEXT_MUTED),
                    speed_box,
                ],
                spacing=14,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=14,
            radius=16,
        )
    )

  return ft.Column(items, spacing=16, expand=True), handles