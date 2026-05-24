#!/usr/bin/env python3
"""Extract one PDB-like model from a PDBQT file for visualization."""

from __future__ import annotations

import argparse
from pathlib import Path


ATOM_RECORDS = ("ATOM  ", "HETATM")


def element_from_atom_name(line: str) -> str:
    name = line[12:16].strip()
    letters = "".join(char for char in name if char.isalpha())
    if not letters:
        return ""
    two_letter = letters[:2].capitalize()
    if two_letter in {"Cl", "Br"}:
        return two_letter
    return letters[0].upper()


def pdb_atom_line_from_pdbqt(line: str) -> str:
    element = element_from_atom_name(line)
    return f"{line[:66]}          {element:>2}"


def convert_model(input_path: Path, output_path: Path, model: int) -> None:
    current_model = 1
    in_requested_model = model == 1
    has_model_records = False
    output_lines: list[str] = [
        f"REMARK extracted from {input_path.name} model {model}",
        "REMARK for visualization only; PDBQT charge/type and torsion tree are omitted",
    ]

    for raw_line in input_path.read_text().splitlines():
        if raw_line.startswith("MODEL"):
            has_model_records = True
            current_model = int(raw_line.split()[1])
            in_requested_model = current_model == model
            continue
        if raw_line.startswith("ENDMDL") and has_model_records and in_requested_model:
            break
        if raw_line.startswith(ATOM_RECORDS) and in_requested_model:
            output_lines.append(pdb_atom_line_from_pdbqt(raw_line))

    if len(output_lines) == 2:
        raise SystemExit(f"model {model} has no atom records in {input_path}")

    output_lines.append("END")
    output_path.write_text("\n".join(output_lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input_pdbqt", type=Path)
    parser.add_argument("output_pdb", type=Path)
    parser.add_argument("--model", type=int, default=1)
    args = parser.parse_args()
    convert_model(args.input_pdbqt, args.output_pdb, args.model)


if __name__ == "__main__":
    main()
