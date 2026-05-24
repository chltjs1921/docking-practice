#!/usr/bin/env python3
"""Calculate heavy-atom pose RMSD between a reference ligand and docked PDBQT."""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from pathlib import Path


ATOM_RECORDS = ("ATOM  ", "HETATM")


@dataclass(frozen=True)
class Atom:
    name: str
    element: str
    xyz: tuple[float, float, float]


def parse_atom(line: str) -> Atom:
    name = line[12:16].strip()
    element = line[76:78].strip()
    if not element:
        fields = line.split()
        element = fields[-1] if line.endswith((" A", " C", " N", "NA", "HD")) else name[0]
    element = "".join(char for char in element if char.isalpha()).upper()
    if len(element) > 1 and element not in {"CL", "BR"}:
        element = element[0]
    return Atom(
        name=name,
        element=element,
        xyz=(float(line[30:38]), float(line[38:46]), float(line[46:54])),
    )


def read_pdb_atoms(path: Path) -> list[Atom]:
    return [
        parse_atom(line)
        for line in path.read_text().splitlines()
        if line.startswith(ATOM_RECORDS)
    ]


def read_pdbqt_models(path: Path) -> list[list[Atom]]:
    models: list[list[Atom]] = []
    current: list[Atom] = []
    saw_model = False

    for line in path.read_text().splitlines():
        if line.startswith("MODEL"):
            saw_model = True
            current = []
            continue
        if line.startswith("ENDMDL"):
            models.append(current)
            current = []
            continue
        if line.startswith(ATOM_RECORDS):
            current.append(parse_atom(line))

    if current or not saw_model:
        models.append(current)
    return [model for model in models if model]


def heavy_atom_map(atoms: list[Atom]) -> dict[str, Atom]:
    result: dict[str, Atom] = {}
    for atom in atoms:
        if atom.element != "H":
            result[atom.name] = atom
    return result


def rmsd(reference: dict[str, Atom], docked: dict[str, Atom]) -> float:
    common_names = sorted(reference.keys() & docked.keys())
    if not common_names:
        raise ValueError("no matched heavy atoms by atom name")

    squared_sum = 0.0
    for name in common_names:
        ref_xyz = reference[name].xyz
        dock_xyz = docked[name].xyz
        squared_sum += sum((dock_xyz[i] - ref_xyz[i]) ** 2 for i in range(3))
    return math.sqrt(squared_sum / len(common_names))


def vina_scores(path: Path) -> list[float | None]:
    scores: list[float | None] = []
    for line in path.read_text().splitlines():
        if line.startswith("REMARK VINA RESULT"):
            fields = line.split()
            scores.append(float(fields[3]))
    return scores


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("reference_pdb", type=Path)
    parser.add_argument("docked_pdbqt", type=Path)
    args = parser.parse_args()

    reference = heavy_atom_map(read_pdb_atoms(args.reference_pdb))
    models = read_pdbqt_models(args.docked_pdbqt)
    scores = vina_scores(args.docked_pdbqt)

    print("model,score_kcal_mol,matched_heavy_atoms,rmsd_angstrom")
    for index, model in enumerate(models, start=1):
        docked = heavy_atom_map(model)
        matched = len(reference.keys() & docked.keys())
        score = scores[index - 1] if index - 1 < len(scores) else None
        score_text = "" if score is None else f"{score:.3f}"
        print(f"{index},{score_text},{matched},{rmsd(reference, docked):.3f}")


if __name__ == "__main__":
    main()
