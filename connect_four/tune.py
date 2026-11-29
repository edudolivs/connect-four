"""Tune heuristic weights with batches: ``python3 -m connect_four.tune``.

Coordinate search: for each weight in turn, a few nearby values play alpha-beta against the
current champion (random openings, each played once per side); a candidate that scores above the
threshold becomes the new champion. Rounds repeat until one changes nothing.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import fields as dataclass_fields
from dataclasses import replace
from typing import Callable

from .agents import DEFAULT_DEPTH
from .arena import MAX_OPENING, MatchResult
from .evaluate import DEFAULT_WEIGHTS, Weights
from .progress import run_match_with_progress

TUNABLE = tuple(f.name for f in dataclass_fields(Weights))
# A candidate must beat the champion by a margin: at 200 games one standard error is ~0.035,
# so 0.55 is ~1.4 standard errors; use more games for a stricter test.
THRESHOLD = 0.55

MatchFn = Callable[..., MatchResult]


def candidates(value: int) -> list[int]:
    """Nearby values to try: one step either way for small weights, half and 1.5x for larger ones."""
    near = {max(0, value - 1), value + 1} if value < 4 else {round(value * 0.5), round(value * 1.5)}
    return sorted(near - {value})


def score_of(result: MatchResult) -> float:
    """Side A's match score: (wins + draws / 2) / games."""
    totals = result.totals(0)
    return (totals["wins"] + totals["draws"] / 2) / result.games


def tune(
    start: Weights = DEFAULT_WEIGHTS,
    fields: tuple[str, ...] = TUNABLE,
    rounds: int = 2,
    games: int = 200,
    depth: int = DEFAULT_DEPTH,
    opening: int = 4,
    seed: int = 0,
    threshold: float = THRESHOLD,
    match_fn: MatchFn = run_match_with_progress,
    report: Callable[[str], None] = print,
) -> Weights:
    """Return the best weights found, starting from ``start``.

    Every trial uses its own seed (``seed + trial number``), so candidates are judged on fresh
    openings rather than fitted to one fixed set.
    """
    champion = start
    trial = 0
    for round_number in range(1, rounds + 1):
        changed = False
        for name in fields:
            current = getattr(champion, name)
            for value in candidates(current):
                candidate = replace(champion, **{name: value})
                result = match_fn(
                    "alphabeta", "alphabeta", games, seed + trial, depth,
                    opening=opening, options_a={"weights": candidate}, options_b={"weights": champion},
                )
                trial += 1
                score = score_of(result)
                adopted = score > threshold
                report(
                    f"round {round_number}  {name:<16}{current:>4} -> {value:<4} score {score:.3f}"
                    + ("  adopted" if adopted else "")
                )
                if adopted:
                    champion = candidate
                    changed = True
                    break
        if not changed:
            break
    report(f"champion: {champion!r}")
    return champion


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python3 -m connect_four.tune", description=__doc__.splitlines()[0])
    parser.add_argument("--fields", default=",".join(TUNABLE), help="comma-separated weights to tune")
    parser.add_argument("--rounds", type=int, default=2)
    parser.add_argument("--games", type=int, default=200, help="games per trial (rounded up to even)")
    parser.add_argument("--depth", type=int, default=DEFAULT_DEPTH)
    parser.add_argument("--opening", type=int, default=4, help="random opening moves per game pair")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--threshold", type=float, default=THRESHOLD)
    args = parser.parse_args(argv)

    names = tuple(n.strip() for n in args.fields.split(",") if n.strip())
    unknown = [n for n in names if n not in TUNABLE]
    if unknown:
        parser.error(f"unknown weights: {', '.join(unknown)} (expected some of {', '.join(TUNABLE)})")
    if not names:
        parser.error("--fields needs at least one weight")
    if not 0 <= args.opening <= MAX_OPENING:
        parser.error(f"--opening must be between 0 and {MAX_OPENING}")
    if args.games < 2 or args.depth < 1 or args.rounds < 1:
        parser.error("--games must be at least 2, --depth and --rounds at least 1")

    print(
        f"tuning {', '.join(names)} from {DEFAULT_WEIGHTS!r}: depth {args.depth}, {args.games + args.games % 2} games "
        f"per trial, {args.opening} opening moves, threshold {args.threshold}, seed {args.seed}"
    )
    try:
        tune(
            DEFAULT_WEIGHTS, names, args.rounds, args.games + args.games % 2,
            args.depth, args.opening, args.seed, args.threshold,
        )
    except KeyboardInterrupt:
        print("\nStopped.")
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
