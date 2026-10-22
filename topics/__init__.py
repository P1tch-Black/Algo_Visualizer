"""One module per topic. Each exposes NAME, ICON, CONFIG and build(page).

To add or remove a topic, edit the TOPICS list at the bottom. The order here
is the order in the sidebar and on the Home page.

Handles available inside each topic's connect(page, handles):
    handles["viz_area"]       recessed canvas: set .content to draw, then page.update()
    handles["value_field"]    the text input (read .value)
    handles["buttons"]        dict: action label -> button (set .on_click)
    handles["get_algorithm"]  function returning the selected algorithm name
    handles["playback"]       dict: "play", "pause", "step", "reset" buttons
    handles["speed_slider"]   the speed slider (read .value, 1 to 10)
Not every page has every handle (for example, Stacks has no algorithm
picker or playback bar).
"""

from . import dijkstra, linked_list, queues, sorting, stacks, trees

TOPICS = [sorting, linked_list, stacks, queues, trees, dijkstra]