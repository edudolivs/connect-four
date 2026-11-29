"""Interactive start menu: play/watch single games or run batches of bot matches."""

from __future__ import annotations

import random
import time
from typing import Callable

from .agents import BOT_KINDS, DEFAULT_DEPTH, KINDS, SEARCH_KINDS, make_agent
from .arena import MAX_OPENING, format_result
from .board import RED, YELLOW
from .game import play_game
from .progress import run_match_with_progress
from .render import player_name

DEFAULT_GAMES = 100

MENU = """
Connect Four
  1) Play or watch a single game
  2) Run a batch of bot matches
  q) Quit"""


class Menu:
    def __init__(
        self,
        input_fn: Callable[[str], str] = input,
        print_fn: Callable[[str], None] = print,
        color: bool = True,
        delay: float = 0.6,
        seed: int | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
        depth: int | None = DEFAULT_DEPTH,
        time_limit: float | None = None,
        iterations: int | None = None,
    ) -> None:
        self._input = input_fn
        self._print = print_fn
        self._color = color
        self._delay = delay
        self._seed = seed
        self._rng = random.Random(seed)
        self._sleep = sleep_fn
        self._depth = depth
        self._time_limit = time_limit
        self._iterations = iterations

    def run(self) -> None:
        while True:
            self._print(MENU)
            choice = self._input("> ").strip().lower()
            if choice == "1":
                self.single_game()
            elif choice == "2":
                self.batch()
            elif choice in ("q", "quit", "exit"):
                return
            else:
                self._print("Please choose 1, 2 or q.")

    def single_game(self) -> None:
        red_kind = self._ask_kind(f"{player_name(RED, self._color)} player", KINDS)
        yellow_kind = self._ask_kind(f"{player_name(YELLOW, self._color)} player", KINDS)
        red = self._agent(red_kind, RED)
        yellow = self._agent(yellow_kind, YELLOW)
        play_game(red, yellow, self._color, self._print, self._delay, self._sleep)

    def batch(self) -> None:
        kind_a = self._ask_kind("Bot A", BOT_KINDS)
        kind_b = self._ask_kind("Bot B", BOT_KINDS)
        games = self._ask_int("Number of games", DEFAULT_GAMES)
        # Random openings only matter for deterministic (search) players.
        searching = kind_a in SEARCH_KINDS or kind_b in SEARCH_KINDS
        opening = self._ask_int("Random opening moves", 0, minimum=0, maximum=MAX_OPENING) if searching else 0
        self._print("")
        result = run_match_with_progress(
            kind_a, kind_b, games, self._seed, self._depth, opening=opening, time_limit=self._time_limit,
            options_a={"iterations": self._iterations}, options_b={"iterations": self._iterations},
        )
        self._print(format_result(result))

    def _agent(self, kind: str, player: int):
        name = player_name(player, self._color) if kind == "human" else None
        return make_agent(
            kind, name, self._rng, self._input, self._print, self._depth, time_limit=self._time_limit,
            iterations=self._iterations,
        )

    def _ask_kind(self, label: str, kinds: tuple[str, ...]) -> str:
        # Numbers follow KINDS everywhere, so "3" is always greedy, whichever list is shown.
        numbered = {str(KINDS.index(kind) + 1): kind for kind in kinds}
        options = ", ".join(f"{n} {kind}" for n, kind in numbered.items())
        while True:
            answer = self._input(f"{label} [{options}]: ").strip().lower()
            if answer in numbered:
                return numbered[answer]
            if answer in kinds:
                return answer
            self._print(f"Please choose one of: {options}.")

    def _ask_int(self, label: str, default: int, minimum: int = 1, maximum: int | None = None) -> int:
        while True:
            answer = self._input(f"{label} [{default}]: ").strip()
            if not answer:
                return default
            if answer.isdigit() and int(answer) >= minimum and (maximum is None or int(answer) <= maximum):
                return int(answer)
            limit = f"from {minimum} to {maximum}" if maximum is not None else f"of at least {minimum}"
            self._print(f"Please type a whole number {limit}.")
