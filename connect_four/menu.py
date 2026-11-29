"""Interactive start menu: play/watch single games or run batches of bot matches."""

from __future__ import annotations

import random
import time
from typing import Callable

from .agents import BOT_KINDS, DEFAULT_DEPTH, KINDS, SEARCH_KINDS, agent_label, heuristic_weights, make_agent
from .arena import format_result
from .board import RED, YELLOW
from .evaluate import HEURISTICS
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
        depth: int = DEFAULT_DEPTH,
    ) -> None:
        self._input = input_fn
        self._print = print_fn
        self._color = color
        self._delay = delay
        self._seed = seed
        self._rng = random.Random(seed)
        self._sleep = sleep_fn
        self._depth = depth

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
        agents = []
        for player in (RED, YELLOW):
            label = player_name(player, self._color)
            kind = self._ask_kind(f"{label} player", KINDS)
            heuristic = self._ask_heuristic(label, kind)
            agents.append(self._agent(kind, player, heuristic))
        play_game(*agents, self._color, self._print, self._delay, self._sleep)

    def batch(self) -> None:
        kind_a = self._ask_kind("Bot A", BOT_KINDS)
        heuristic_a = self._ask_heuristic("Bot A", kind_a)
        kind_b = self._ask_kind("Bot B", BOT_KINDS)
        heuristic_b = self._ask_heuristic("Bot B", kind_b)
        games = self._ask_int("Number of games", DEFAULT_GAMES)
        # Random openings only matter for deterministic (search) players.
        opening = self._ask_int("Random opening moves", 0, minimum=0) if heuristic_a or heuristic_b else 0
        self._print("")
        result = run_match_with_progress(
            kind_a, kind_b, games, self._seed, self._depth,
            opening=opening,
            weights_a=heuristic_weights(heuristic_a),
            weights_b=heuristic_weights(heuristic_b),
            label_a=agent_label(kind_a, heuristic_a),
            label_b=agent_label(kind_b, heuristic_b),
        )
        self._print(format_result(result))

    def _agent(self, kind: str, player: int, heuristic: str | None = None):
        name = player_name(player, self._color) if kind == "human" else None
        return make_agent(
            kind, name, self._rng, self._input, self._print, self._depth, heuristic_weights(heuristic)
        )

    def _ask_heuristic(self, label: str, kind: str) -> str | None:
        """Search agents need a heuristic; there is no default, so the choice is always explicit."""
        if kind not in SEARCH_KINDS:
            return None
        numbered = {str(i): name for i, name in enumerate(HEURISTICS, start=1)}
        options = ", ".join(f"{n} {name}" for n, name in numbered.items())
        while True:
            answer = self._input(f"{label} heuristic [{options}]: ").strip().lower()
            if answer in numbered:
                return numbered[answer]
            if answer in HEURISTICS:
                return answer
            self._print(f"Please choose one of: {options}.")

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

    def _ask_int(self, label: str, default: int, minimum: int = 1) -> int:
        while True:
            answer = self._input(f"{label} [{default}]: ").strip()
            if not answer:
                return default
            if answer.isdigit() and int(answer) >= minimum:
                return int(answer)
            self._print(f"Please type a whole number of at least {minimum}.")
