#!/usr/bin/env python3
"""Summarize PDBQT records used in the docking exercise."""

from __future__ import annotations

import argparse
from pathlib import Path


ATOM_RECORDS = ("ATOM  ", "HETATM")


def atom_lines(path: Path) -> list[str]:
    return [
        line.rstrip("\n")
        for line in path.read_text().splitlines()
        if line.startswith(ATOM_RECORDS)
    ]


def count_records(path: Path) -> dict[str, int]:
    counts = {
        "atoms": 0,
        "models": 0,
        "branches": 0,
        "torsdof": 0,
        "vina_results": 0,
    }
    for line in path.read_text().splitlines():
        if line.startswith(ATOM_RECORDS):
            counts["atoms"] += 1
        elif line.startswith("MODEL"):
            counts["models"] += 1
        elif line.startswith("BRANCH"):
            counts["branches"] += 1
        elif line.startswith("TORSDOF"):
            counts["torsdof"] = int(line.split()[1])
        elif line.startswith("REMARK VINA RESULT"):
            counts["vina_results"] += 1
    return counts


def atom_type(line: str) -> str:
    fields = line.split()
    return fields[-1] if fields else ""


def charge(line: str) -> float | None:
    fields = line.split()
    if len(fields) < 2:
        return None
    try:
        return float(fields[-2])
    except ValueError:
        return None


def summarize(path: Path, preview: int) -> None:
    counts = count_records(path)
    lines = atom_lines(path)
    charges = [value for line in lines if (value := charge(line)) is not None]
    atom_types = sorted({atom_type(line) for line in lines if atom_type(line)})

    print(f"file: {path}")
    print(f"atoms: {counts['atoms']}")
    print(f"models: {counts['models'] or 1}")
    print(f"branches: {counts['branches']}")
    print(f"torsdof: {counts['torsdof']}")
    print(f"vina_result_lines: {counts['vina_results']}")
    print(f"autodock_atom_types: {', '.join(atom_types)}")
    if charges:
        print(f"partial_charge_range: {min(charges):.3f} to {max(charges):.3f}")

    print("\nfirst atom records:")
    for line in lines[:preview]:
        print(line)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdbqt", type=Path)
    parser.add_argument("--preview", type=int, default=8)
    args = parser.parse_args()
    summarize(args.pdbqt, args.preview)


if __name__ == "__main__":
    main()
