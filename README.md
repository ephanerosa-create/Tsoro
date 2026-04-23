# Tsoro

A playable Python implementation of **Tsoro**, a Zimbabwean Shona four-row mancala game.

## Features
- Classic 4-row Tsoro board with configurable holes per row (default 8).
- Standard sowing + relay mechanic.
- Vertical + diagonal captures on inner-row finish.
- Optional bonus captures (configurable count).
- Optional heads (misoro) rule support.
- Endgame single-stone move restrictions.
- Simple terminal UI to play two-player locally.

## Quick start
```bash
python tsoro.py
```

## Preview a sample game
```bash
python tsoro.py --preview
```

This runs a short scripted sequence and prints board states after each move so you can quickly see gameplay flow.

On each turn, enter a move as:
```text
<row> <col>
```

Board rows are indexed `0..3`:
- Player 0 owns rows `0` (outer) and `1` (inner).
- Player 1 owns rows `2` (inner) and `3` (outer).

Columns are indexed left-to-right as shown in the board display.

## Running tests
```bash
pytest -q
```
