import argparse
import curses
import json
import os
import sys
from curses.textpad import rectangle

APP_TITLE = "TERMINAL VISUALIZER"  # shown at the top of the screen; edit freely

# ─── Layout constants ────────────────────────────────────────────────────
MIN_HEIGHT = 14
MIN_WIDTH = 40

# ─── Theme colors ────────────────────────────────────────────────────────
COLOR_TITLE = curses.COLOR_CYAN
COLOR_HIGHLIGHT_BG = [58, 58, 80]  # selected-row / active-tab background, same as ~/HydroToDo


def to_curses_color(color):
    # curses uses a 0-1000 scale for RGB, not 0-255.
    r, g, b = color
    return (r * 1000 // 255, g * 1000 // 255, b * 1000 // 255)


def load_items(path):
    with open(path) as f:
        content = f.read()
    if not content.strip():
        return []
    return json.loads(content)


def save_items(path, items):
    with open(path, "w") as f:
        f.write(json.dumps(items, indent=2, ensure_ascii=False) + "\n")


def draw_title(stdscr, width):
    x = max(0, (width - len(APP_TITLE)) // 2)
    try:
        rectangle(stdscr, 0, x - 2, 2, x + len(APP_TITLE) + 1)
        stdscr.addstr(1, x, APP_TITLE, curses.color_pair(1) | curses.A_BOLD)
    except curses.error:
        pass


def draw_tabs(stdscr, y, width, labels, current_tab):
    tab_strs = [f" {label} " for label in labels]
    total_width = sum(len(s) for s in tab_strs) + (len(tab_strs) - 1)
    x = max(0, (width - total_width) // 2)
    for i, s in enumerate(tab_strs):
        attr = curses.color_pair(2) | curses.A_BOLD if i == current_tab else curses.A_BOLD
        try:
            stdscr.addstr(y, x, s, attr)
        except curses.error:
            pass
        x += len(s) + 1


def draw_list(stdscr, y, x, height, width, items, selected):
    try:
        rectangle(stdscr, y, x, y + height - 1, x + width - 1)
        visible_rows = height - 2
        top = max(0, selected - visible_rows + 1) if selected >= visible_rows else 0

        for row_offset, i in enumerate(range(top, min(len(items), top + visible_rows))):
            row = y + 1 + row_offset
            attr = curses.color_pair(2) | curses.A_BOLD if i == selected else 0
            line = items[i].get("title", "")[: width - 4].ljust(width - 4)
            stdscr.addstr(row, x + 2, line, attr)
    except curses.error:
        pass  # writing to the bottom-right cell raises; safe to ignore


def draw_too_small(stdscr, height, width):
    message = f"Terminal too small ({width}x{height}) — need at least {MIN_WIDTH}x{MIN_HEIGHT}"
    try:
        stdscr.addstr(0, 0, message[:width])
    except curses.error:
        pass


def move_selected_item(tabs_items, paths, selected, from_tab, to_tab):
    items = tabs_items[from_tab]
    index = selected[from_tab]
    if to_tab == from_tab or not items or not (0 <= index < len(items)):
        return

    item = items.pop(index)
    tabs_items[to_tab].append(item)
    save_items(paths[from_tab], tabs_items[from_tab])
    save_items(paths[to_tab], tabs_items[to_tab])

    selected[from_tab] = min(index, len(items) - 1) if items else 0


def main(stdscr, labels, paths, tabs_items):
    curses.curs_set(0)
    curses.use_default_colors()

    if curses.can_change_color():
        curses.init_color(11, *to_curses_color(COLOR_HIGHLIGHT_BG))
        curses.init_pair(2, curses.COLOR_WHITE, 11)
    else:
        curses.init_pair(2, curses.COLOR_BLACK, curses.COLOR_WHITE)
    curses.init_pair(1, COLOR_TITLE, -1)

    stdscr.timeout(100)
    current_tab = 0
    selected = [0] * len(tabs_items)

    while True:
        stdscr.erase()
        height, width = stdscr.getmaxyx()

        if height < MIN_HEIGHT or width < MIN_WIDTH:
            draw_too_small(stdscr, height, width)
        else:
            draw_title(stdscr, width)

            tab_bar_y = 4
            draw_tabs(stdscr, tab_bar_y, width, labels, current_tab)

            list_y = tab_bar_y + 2
            # Inset by 1 column: a box whose bottom-right corner lands on the
            # terminal's literal last cell (height-1, width-1) makes curses
            # raise on that addch, aborting the draw before it finishes.
            draw_list(stdscr, list_y, 0, height - list_y - 1, width - 1,
                      tabs_items[current_tab], selected[current_tab])

        stdscr.refresh()

        key = stdscr.getch()
        if key == curses.KEY_RESIZE:
            continue
        elif key in (curses.KEY_UP, ord("k")):
            selected[current_tab] = max(0, selected[current_tab] - 1)
        elif key in (curses.KEY_DOWN, ord("j")):
            selected[current_tab] = min(max(0, len(tabs_items[current_tab]) - 1), selected[current_tab] + 1)
        elif key in (curses.KEY_LEFT, ord("h")):
            if current_tab > 0:
                current_tab -= 1
        elif key in (curses.KEY_RIGHT, ord("l")):
            if current_tab < len(tabs_items) - 1:
                current_tab += 1
        elif key == ord("H"):  # move the selected item to the tab on the left
            if current_tab > 0:
                move_selected_item(tabs_items, paths, selected, current_tab, current_tab - 1)
        elif key == ord("L"):  # move the selected item to the tab on the right
            if current_tab < len(tabs_items) - 1:
                move_selected_item(tabs_items, paths, selected, current_tab, current_tab + 1)
        elif key in (ord("q"), ord("Q")):
            break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Terminal viewer: each JSON file becomes a tab (switch with h/l or the "
                     "arrow keys) listing that file's titles, one per line, with the current "
                     "line highlighted (j/k or the arrow keys). H/L move the "
                     "selected item into the adjacent tab's file.")
    parser.add_argument("files", nargs="+", help="JSON file(s) (list of objects with a \"title\" field)")
    args = parser.parse_args()

    try:
        tabs_items = [load_items(f) for f in args.files]
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"viewer.py: {e}")

    labels = [os.path.basename(f) for f in args.files]
    curses.wrapper(main, labels, args.files, tabs_items)
