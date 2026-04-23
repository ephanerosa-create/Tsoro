"""Tsoro (Shona mancala) implementation.

This module provides a configurable engine and a simple terminal UI for the
classic four-row Tsoro rule set described by J. B. Matthews (1964).
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import List, Optional, Tuple


Player = int  # 0 or 1


@dataclass
class RuleConfig:
    """Configuration for optional Tsoro rule variants."""

    holes_per_row: int = 8
    bonus_capture_holes: int = 0
    allow_heads: bool = False
    # Heads are represented as (row, col) in global board coordinates.
    heads: Tuple[Tuple[int, int], ...] = ()


@dataclass
class MoveResult:
    player: Player
    start_hole: Tuple[int, int]
    end_hole: Tuple[int, int]
    captured: int
    captured_from: List[Tuple[int, int]]
    relay_stopped_on_head: bool = False


class InvalidMove(ValueError):
    """Raised when a player attempts an invalid move."""


class TsoroGame:
    """Core game state and rules for a two-player Tsoro game."""

    def __init__(self, config: Optional[RuleConfig] = None) -> None:
        self.config = config or RuleConfig()
        n = self.config.holes_per_row
        # Rows 0-1 belong to player 0 (near side), rows 2-3 belong to player 1.
        # Rows 0 and 3 are outer rows (start with 2 stones). Inner rows are 1 and 2.
        self.board: List[List[int]] = [
            [2] * n,
            [0] * n,
            [0] * n,
            [2] * n,
        ]
        self.captured = [0, 0]
        self.current_player: Player = 0

    @property
    def n(self) -> int:
        return self.config.holes_per_row

    def player_rows(self, player: Player) -> Tuple[int, int]:
        return (0, 1) if player == 0 else (2, 3)

    def outer_row(self, player: Player) -> int:
        return 0 if player == 0 else 3

    def inner_row(self, player: Player) -> int:
        return 1 if player == 0 else 2

    def owned_by_player(self, row: int, player: Player) -> bool:
        return row in self.player_rows(player)

    def opponent(self, player: Player) -> Player:
        return 1 - player

    def next_hole(self, row: int, col: int, player: Player) -> Tuple[int, int]:
        """Counter-clockwise successor restricted to player's own two rows."""
        outer, inner = self.player_rows(player)

        if row == outer:
            if col < self.n - 1:
                return outer, col + 1
            return inner, self.n - 1

        # inner row
        if col > 0:
            return inner, col - 1
        return outer, 0

    def opposite_holes(self, row: int, col: int, player: Player) -> List[Tuple[int, int]]:
        """Return potential capture holes on opponent side for a finishing inner-row hole."""
        opp = self.opponent(player)
        opp_inner = self.inner_row(opp)
        opp_outer = self.outer_row(opp)

        targets: List[Tuple[int, int]] = []
        # Vertical target always available.
        targets.append((opp_inner, col))
        # Diagonal target only captured if vertical had stones.
        targets.append((opp_outer, col))
        return targets

    def total_stones(self, player: Player) -> int:
        return sum(self.board[r][c] for r in self.player_rows(player) for c in range(self.n))

    def legal_moves(self, player: Optional[Player] = None) -> List[Tuple[int, int]]:
        """Generate legal (row, col) starts for the given player."""
        p = self.current_player if player is None else player
        moves: List[Tuple[int, int]] = []
        rows = self.player_rows(p)

        has_multis = any(self.board[r][c] > 1 for r in rows for c in range(self.n))
        if has_multis:
            for r in rows:
                for c in range(self.n):
                    if self.board[r][c] > 1:
                        moves.append((r, c))
            return moves

        # Endgame with singles: only from singles into empty next hole.
        for r in rows:
            for c in range(self.n):
                if self.board[r][c] == 1:
                    nr, nc = self.next_hole(r, c, p)
                    if self.board[nr][nc] == 0:
                        moves.append((r, c))
        return moves

    def _validate_move(self, row: int, col: int, player: Player) -> None:
        if not self.owned_by_player(row, player):
            raise InvalidMove("You can only move from your own rows.")
        if not (0 <= col < self.n):
            raise InvalidMove("Column out of range.")

        legal = set(self.legal_moves(player))
        if (row, col) not in legal:
            if not legal:
                raise InvalidMove("No legal moves available.")
            raise InvalidMove("Illegal move for current phase/rules.")

    def play_move(self, row: int, col: int, stop_on_head: bool = False) -> MoveResult:
        p = self.current_player
        self._validate_move(row, col, p)

        stones = self.board[row][col]
        self.board[row][col] = 0

        cr, cc = row, col
        relay_stopped_on_head = False

        while True:
            while stones > 0:
                cr, cc = self.next_hole(cr, cc, p)
                self.board[cr][cc] += 1
                stones -= 1

            if (
                self.config.allow_heads
                and stop_on_head
                and (cr, cc) in self.config.heads
                and self.board[cr][cc] > 1
            ):
                relay_stopped_on_head = True
                break

            # Relay continues when landing in occupied hole (>1 after drop).
            if self.board[cr][cc] > 1:
                stones = self.board[cr][cc]
                self.board[cr][cc] = 0
                continue

            # Turn ends on empty-landing equivalent (hole has exactly one after drop).
            break

        captured = 0
        captured_from: List[Tuple[int, int]] = []

        # Capture: final stone lands in an empty hole on player's inner row.
        if cr == self.inner_row(p) and self.board[cr][cc] == 1:
            opp_inner, opp_outer = self.opposite_holes(cr, cc, p)
            vi_r, vi_c = opp_inner
            vertical_stones = self.board[vi_r][vi_c]
            if vertical_stones > 0:
                captured += vertical_stones
                captured_from.append((vi_r, vi_c))
                self.board[vi_r][vi_c] = 0

                do_r, do_c = opp_outer
                diagonal_stones = self.board[do_r][do_c]
                if diagonal_stones > 0:
                    captured += diagonal_stones
                    captured_from.append((do_r, do_c))
                    self.board[do_r][do_c] = 0

                # Optional bonus captures from additional occupied opponent holes.
                bonus = self.config.bonus_capture_holes
                if bonus > 0:
                    opp_rows = self.player_rows(self.opponent(p))
                    occupied = [
                        (r, c)
                        for r in opp_rows
                        for c in range(self.n)
                        if self.board[r][c] > 0 and (r, c) not in captured_from
                    ]
                    # Deterministic policy for engine simplicity: highest-stone holes first.
                    occupied.sort(key=lambda rc: self.board[rc[0]][rc[1]], reverse=True)
                    for r, c in occupied[:bonus]:
                        captured += self.board[r][c]
                        captured_from.append((r, c))
                        self.board[r][c] = 0

        self.captured[p] += captured
        result = MoveResult(
            player=p,
            start_hole=(row, col),
            end_hole=(cr, cc),
            captured=captured,
            captured_from=captured_from,
            relay_stopped_on_head=relay_stopped_on_head,
        )

        self.current_player = self.opponent(self.current_player)
        return result

    def winner(self) -> Optional[Player]:
        if self.total_stones(0) == 0:
            return 1
        if self.total_stones(1) == 0:
            return 0
        return None

    def is_game_over(self) -> bool:
        return self.winner() is not None

    def render(self) -> str:
        """Return a simple textual board view."""
        n = self.n
        top_outer = " ".join(f"{x:2d}" for x in self.board[3])
        top_inner = " ".join(f"{x:2d}" for x in self.board[2])
        bot_inner = " ".join(f"{x:2d}" for x in self.board[1])
        bot_outer = " ".join(f"{x:2d}" for x in self.board[0])

        idx = " ".join(f"{i:2d}" for i in range(n))
        return (
            f"      cols: {idx}\n"
            f"P1 out:   {top_outer}\n"
            f"P1 in :   {top_inner}\n"
            f"P0 in :   {bot_inner}\n"
            f"P0 out:   {bot_outer}\n"
            f"Captured -> P0: {self.captured[0]}, P1: {self.captured[1]}\n"
            f"Turn: P{self.current_player}"
        )


def _parse_move(text: str, game: TsoroGame) -> Tuple[int, int, bool]:
    text = text.strip().lower()
    if not text:
        raise InvalidMove("Enter move as '<row> <col>' optionally followed by 'h'.")

    parts = text.split()
    if len(parts) not in (2, 3):
        raise InvalidMove("Format must be: <row> <col> [h]")

    row = int(parts[0])
    col = int(parts[1])
    stop_on_head = len(parts) == 3 and parts[2] == "h"

    if stop_on_head and not game.config.allow_heads:
        raise InvalidMove("Heads rule is disabled in this game.")

    return row, col, stop_on_head


def run_cli() -> None:
    print("Tsoro CLI")
    game = TsoroGame()

    while not game.is_game_over():
        print("\n" + game.render())
        legal = game.legal_moves()
        if not legal:
            print(f"Player {game.current_player} has no legal moves and loses.")
            game.current_player = game.opponent(game.current_player)
            break

        print(f"Legal starts: {legal}")
        raw = input("Enter move '<row> <col>' (or 'quit'): ")
        if raw.strip().lower() in {"q", "quit", "exit"}:
            print("Game aborted.")
            return

        try:
            r, c, h = _parse_move(raw, game)
            res = game.play_move(r, c, stop_on_head=h)
        except (InvalidMove, ValueError) as exc:
            print(f"Invalid move: {exc}")
            continue

        if res.captured:
            print(f"Player {res.player} captured {res.captured} from {res.captured_from}.")

    win = game.winner()
    print("\n" + game.render())
    if win is None:
        print("No winner.")
    else:
        print(f"Player {win} wins!")


def preview_game(moves: Optional[List[Tuple[int, int]]] = None, steps: int = 8) -> None:
    """Run a short non-interactive preview of a game."""
    game = TsoroGame()
    print("Tsoro preview (scripted moves)")
    print(game.render())
    print("-" * 60)

    for idx in range(1, steps + 1):
        if game.is_game_over():
            break
        legal = game.legal_moves()
        if not legal:
            print(f"Step {idx}: P{game.current_player} has no legal moves.")
            break

        if moves and idx <= len(moves) and moves[idx - 1] in legal:
            r, c = moves[idx - 1]
        else:
            # Deterministic default for preview: pick the first legal move.
            r, c = legal[0]

        result = game.play_move(r, c)
        print(f"Step {idx}: P{result.player} played {(r, c)} -> ended at {result.end_hole}")
        if result.captured:
            print(f"  captured {result.captured} stones from {result.captured_from}")
        print(game.render())
        print("-" * 60)

    if game.winner() is None:
        print("Preview complete. Continue in interactive mode with: python tsoro.py")
    else:
        print(f"Preview winner: P{game.winner()}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Play or preview Tsoro.")
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Run a short scripted preview instead of interactive mode.",
    )
    args = parser.parse_args()

    if args.preview:
        preview_game()
        return

    run_cli()


if __name__ == "__main__":
    main()
