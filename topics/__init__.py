"""One module per topic. Each exposes NAME, ICON, CONFIG and build(page).

To add or remove a topic, edit the TOPICS list at the bottom. The order here
is the order in the sidebar and on the Home page.

Handles available inside each topic's connect(page, handles):
    handles["viz_area"]       recessed canvas: set .content to draw, then page.update()
    handles["value_field"]    the text input (read .value)
    handles["buttons"]        dict: action label -> button (set .on_click)
    handles["get_algorithm"]  function returning the selected algorithm name
    handles["playback"]       dict: "play", "pause", "step", "reset" buttons
    handles["speed_slider"]   the speed slider (positions 1 to 10; use
                              neo_ui.step_delay(handles, seconds_at_1x))
Not every page has every handle (for example, Stacks has no algorithm
picker or playback bar).
"""

from . import arrays, graphs, linked_list, queues, sorting, stacks, trees

TOPICS = [arrays, sorting, linked_list, stacks, queues, trees, graphs]