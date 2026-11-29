"""Entry point: ``python3 -m connect_four`` opens the menu; flags skip it.

Examples:
    python3 -m connect_four                                  # menu
    python3 -m connect_four --red human --yellow greedy      # single game
    python3 -m connect_four --red greedy --yellow random --games 1000 --seed 42   # batch
    python3 -m connect_four --red human --yellow alphabeta --time 1      # play against alpha-beta
    python3 -m connect_four --red alphabeta --yellow minimax --games 20 --depth 5  # compare search
    python3 -m connect_four --red mcts --yellow alphabeta --games 20 --iterations 2000 --opening 4  # MCTS vs alpha-beta
    python3 -m connect_four --red alphabeta --yellow alphabeta --games 200 --opening 4  # varied games
"""

from __future__ import annotations

import argparse
import random
import sys

from .agents import BOT_KINDS, DEFAULT_DEPTH, DEFAULT_ITERATIONS, KINDS, make_agent
from .arena import MAX_OPENING, format_result
from .board import RED, YELLOW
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
        "--depth", type=int,
        help=f"search depth in plies for minimax/alphabeta players (default {DEFAULT_DEPTH}; "
        "with --time, an optional cap on alphabeta's iterative deepening)",
    )
    parser.add_argument(
        "--time", type=float,
        help="seconds per move for alphabeta and mcts players: iterative deepening instead of a fixed "
        "depth, rollouts until time is up (batches are then not reproducible from the seed alone)",
    )
    parser.add_argument(
        "--iterations", type=int,
        help=f"MCTS rollouts per move (default {DEFAULT_ITERATIONS}; with --time, an optional cap)",
    )
    parser.add_argument(
        "--opening", type=int, default=0,
        help="batches: random moves played before the bots take over; each opening is played once "
        "per side when --games is even (default 0)",
    )
    parser.add_argument("--delay", type=float, default=0.6, help="seconds between moves when watching bots (default 0.6)")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    color = use_color()

    if args.depth is not None and args.depth < 1:
        parser.error("--depth must be at least 1")
    if args.iterations is not None and args.iterations < 1:
        parser.error("--iterations must be at least 1")
    if args.time is not None and args.time <= 0:
        parser.error("--time must be positive")
    if not 0 <= args.opening <= MAX_OPENING:
        parser.error(f"--opening must be between 0 and {MAX_OPENING}")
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
                opening=args.opening, time_limit=args.time, options_a={"iterations": args.iterations},
                options_b={"iterations": args.iterations},
            )
            print(format_result(result))
        elif args.red or args.yellow:
            rng = random.Random(args.seed)

            def agent(kind: str | None, player: int):
                kind = kind or "human"
                name = player_name(player, color) if kind == "human" else None
                return make_agent(kind, name, rng, depth=args.depth, time_limit=args.time,
                                  iterations=args.iterations)

            play_game(agent(args.red, RED), agent(args.yellow, YELLOW), color=color, delay=args.delay)
        else:
            Menu(color=color, delay=args.delay, seed=args.seed, depth=args.depth, time_limit=args.time,
                 iterations=args.iterations).run()
    except (KeyboardInterrupt, EOFError):
        print("\nBye.")
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
