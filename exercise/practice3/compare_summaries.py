#!/usr/bin/env python3
"""Compare best Vina scores from two practice 3 summary CSV files."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


def read_scores(path: Path) -> dict[str, tuple[str, float | None]]:
    rows: dict[str, tuple[str, float | None]] = {}
    with path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            score_text = row.get("best_score_kcal_mol", "")
            score = float(score_text) if score_text else None
            rows[row["mol_id"]] = (row.get("prep_backend", path.parent.name), score)
    return rows


def score_text(score: float | None) -> str:
    return "" if score is None else f"{score:.3f}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    args = parser.parse_args()

    left = read_scores(args.left)
    right = read_scores(args.right)
    left_backend = next(iter(left.values()))[0] if left else "left"
    right_backend = next(iter(right.values()))[0] if right else "right"

    print(f"mol_id,{left_backend}_score,{right_backend}_score,delta_right_minus_left")
    for mol_id in sorted(left.keys() | right.keys()):
        left_score = left.get(mol_id, ("", None))[1]
        right_score = right.get(mol_id, ("", None))[1]
        delta = None if left_score is None or right_score is None else right_score - left_score
        print(
            f"{mol_id},{score_text(left_score)},{score_text(right_score)},"
            f"{score_text(delta)}"
        )


if __name__ == "__main__":
    main()
