# Terminal Visualizer

A minimal, full-screen terminal viewer with a two-column layout. Built with
Python's standard-library `curses` module — inspired by
[HydroToDo](https://github.com/GHeier/HydroToDo)'s single-file, no-dependency
approach, but stripped down to just the layout skeleton.

Right now both columns are filled with placeholder content — swap out
`COLUMN_1_ITEMS` / `COLUMN_2_ITEMS` (and however you load them) in
`viewer.py` for real data.

## Requirements

- Python 3
- `curses` (standard library on Linux/macOS/WSL; Windows needs
  `pip install windows-curses`)

## Usage

```bash
python3 viewer.py
```

Press `q` to quit. Resizing the terminal reflows the columns automatically.

## Adding data

No persistence is wired up yet. For a read-mostly viewer like this, the
standard-library `json` module (`json.load` / `json.dump`) is a simple, fully
adequate choice — no extra dependency needed. Reach for something heavier
(like SQLite, which HydroToDo uses) only if you need concurrent writes or
more complex per-item state.
