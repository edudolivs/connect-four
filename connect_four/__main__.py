"""Entry point: ``python3 -m connect_four`` opens the menu; flags skip it.

Examples:
    python3 -m connect_four                                  # menu
    python3 -m connect_four --red human --yellow greedy      # single game
    python3 -m connect_four --red greedy --yellow random --games 1000 --seed 42   # batch
    python3 -m connect_four --red human --yellow alphabeta --yellow-heuristic refined --depth 7
    python3 -m connect_four --red alphabeta --red-heuristic refined \
        --yellow alphabeta --yellow-heuristic baseline --games 200 --opening 4   # compare heuristics
"""

from __future__ import annotations

import argparse
import random
import sys

from .agents import BOT_KINDS, DEFAULT_DEPTH, KINDS, SEARCH_KINDS, agent_label, heuristic_weights, make_agent
from .arena import format_result
from .board import RED, YELLOW
from .evaluate import HEURISTICS
from .game import play_game
from .menu import Menu
from .progress import run_match_with_progress
from .render import player_name, use_color


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m connect_four",
        description="Connect Four in the terminal. Without --red/--yellow/--games, opens a menu.",
    )
    parser.add_argument("--red", choices=KINDS, help="Red player (moves first)")
    parser.add_argument("--yellow", choices=KINDS, help="Yellow player")
    parser.add_argument("--games", type=int, help="run a batch of N bot games (sides alternate)")
    parser.add_argument("--seed", type=int, help="random seed, for reproducible runs")
    parser.add_argument(
        "--depth", type=int, default=DEFAULT_DEPTH,
        help=f"search depth in plies for minimax/alphabeta players (default {DEFAULT_DEPTH})",
    )
    for side in ("red", "yellow"):
        parser.add_argument(
            f"--{side}-heuristic", choices=tuple(HEURISTICS),
            help=f"heuristic for a {side} minimax/alphabeta player (required for them)",
        )
    parser.add_argument(
        "--opening", type=int, default=0,
        help="batches: random moves played before the bots take over, each opening once per side (default 0)",
    )
    parser.add_argument("--delay", type=float, default=0.6, help="seconds between moves when watching bots (default 0.6)")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    color = use_color()

    if args.depth < 1:
        parser.error("--depth must be at least 1")
    for side in ("red", "yellow"):
        kind, heuristic = getattr(args, side), getattr(args, f"{side}_heuristic")
        if kind in SEARCH_KINDS and heuristic is None:
            parser.error(f"--{side} {kind} needs --{side}-heuristic ({', '.join(HEURISTICS)})")
        if kind not in SEARCH_KINDS and heuristic is not None:
            parser.error(f"--{side}-heuristic only applies to search agents ({', '.join(SEARCH_KINDS)})")
    if args.opening < 0:
        parser.error("--opening must be at least 0")
    if args.opening and args.games is None:
        parser.error("--opening only applies to batches (--games)")
    if args.games is not None:
        if args.games < 1:
            parser.error("--games must be at least 1")
        if args.red not in BOT_KINDS or args.yellow not in BOT_KINDS:
            parser.error(f"--games needs --red and --yellow set to bots ({', '.join(BOT_KINDS)})")

    try:
        if args.games is not None:
            result = run_match_with_progress(
                args.red, args.yellow, args.games, args.seed, args.depth,
                opening=args.opening,
                weights_a=heuristic_weights(args.red_heuristic),
                weights_b=heuristic_weights(args.yellow_heuristic),
                label_a=agent_label(args.red, args.red_heuristic),
                label_b=agent_label(args.yellow, args.yellow_heuristic),
            )
            print(format_result(result))
        elif args.red or args.yellow:
            rng = random.Random(args.seed)

            def agent(kind: str | None, player: int, heuristic: str | None):
                kind = kind or "human"
                name = player_name(player, color) if kind == "human" else None
                return make_agent(kind, name, rng, depth=args.depth, weights=heuristic_weights(heuristic))

            play_game(
                agent(args.red, RED, args.red_heuristic),
                agent(args.yellow, YELLOW, args.yellow_heuristic),
                color=color, delay=args.delay,
            )
        else:
            Menu(color=color, delay=args.delay, seed=args.seed, depth=args.depth).run()
    except (KeyboardInterrupt, EOFError):
        print("\nBye.")
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
