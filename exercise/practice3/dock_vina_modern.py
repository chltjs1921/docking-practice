#!/usr/bin/env python3
"""Small modern Vina automation for practice 3.

The workflow is intentionally explicit:
SMILES -> RDKit 3D SDF -> ligand PDBQT preparation -> Vina docked PDBQT -> CSV summary.
"""

from __future__ import annotations

import argparse
import csv
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Ligand:
    mol_id: str
    smiles: str


def read_ligands(path: Path, limit: int | None) -> list[Ligand]:
    ligands: list[Ligand] = []
    for line_number, raw_line in enumerate(path.read_text().splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        fields = line.split()
        if len(fields) < 2:
            raise ValueError(f"{path}:{line_number}: expected '<id> <smiles>'")
        ligands.append(Ligand(fields[0], fields[1]))
        if limit is not None and len(ligands) >= limit:
            break
    return ligands


def require_executable(name: str, hint: str | None = None) -> str:
    executable = shutil.which(name)
    if executable is None:
        message = [f"missing executable: {name}"]
        if hint:
            message.append(hint)
        else:
            message.append("Activate the docking environment first, for example: conda activate docking")
        raise SystemExit("\n".join(message))
    return executable


def generate_3d_sdf(smiles: str, mol_id: str, output_sdf: Path, seed: int) -> None:
    try:
        from rdkit import Chem
        from rdkit.Chem import AllChem
    except ImportError as error:
        raise SystemExit(
            "RDKit is required for 3D ligand generation. "
            "Activate the docking conda environment first."
        ) from error

    molecule = Chem.MolFromSmiles(smiles)
    if molecule is None:
        raise ValueError(f"RDKit could not parse SMILES for {mol_id}: {smiles}")

    molecule = Chem.AddHs(molecule)
    params = AllChem.ETKDGv3()
    params.randomSeed = seed
    status = AllChem.EmbedMolecule(molecule, params)
    if status != 0:
        raise RuntimeError(f"RDKit conformer generation failed for {mol_id}")
    AllChem.MMFFOptimizeMolecule(molecule, maxIters=500)
    molecule.SetProp("_Name", mol_id)

    writer = Chem.SDWriter(str(output_sdf))
    writer.write(molecule)
    writer.close()


def run_command(command: list[str], cwd: Path | None = None) -> None:
    result = subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if result.returncode != 0:
        joined = " ".join(command)
        raise RuntimeError(f"command failed: {joined}\n{result.stdout}")


def sdf_to_pdbqt_obabel(obabel: str, input_sdf: Path, output_pdbqt: Path) -> None:
    run_command([obabel, str(input_sdf), "-O", str(output_pdbqt)])


def sdf_to_pdbqt_meeko(meeko: str, input_sdf: Path, output_pdbqt: Path) -> None:
    run_command([meeko, "-i", str(input_sdf), "-o", str(output_pdbqt)])


def dock_ligand(
    vina: str,
    config: Path,
    ligand_pdbqt: Path,
    output_pdbqt: Path,
    log_path: Path,
    seed: int,
) -> None:
    command = [
        vina,
        "--config",
        str(config.name),
        "--ligand",
        str(ligand_pdbqt.resolve()),
        "--out",
        str(output_pdbqt.resolve()),
        "--seed",
        str(seed),
    ]
    result = subprocess.run(
        command,
        cwd=config.parent,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    log_path.write_text(result.stdout)
    if result.returncode != 0:
        raise RuntimeError(f"vina failed for {ligand_pdbqt.name}; see {log_path}")


def vina_scores(path: Path) -> list[float]:
    scores: list[float] = []
    for line in path.read_text().splitlines():
        if line.startswith("REMARK VINA RESULT"):
            scores.append(float(line.split()[3]))
    return scores


def write_summary(rows: list[dict[str, str]], output_csv: Path) -> None:
    fieldnames = ["mol_id", "status", "prep_backend", "best_score_kcal_mol", "poses", "message"]
    with output_csv.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def process_ligand(
    ligand: Ligand,
    args: argparse.Namespace,
    prep_executable: str,
    vina: str,
) -> dict[str, str]:
    ligand_dir = args.out / ligand.mol_id
    ligand_dir.mkdir(parents=True, exist_ok=True)

    sdf_path = ligand_dir / f"{ligand.mol_id}.sdf"
    pdbqt_path = ligand_dir / f"{ligand.mol_id}.pdbqt"
    docked_path = ligand_dir / f"dock_{ligand.mol_id}.pdbqt"
    log_path = ligand_dir / "vina.log"

    try:
        generate_3d_sdf(ligand.smiles, ligand.mol_id, sdf_path, args.seed)
        if args.prep_backend == "obabel":
            sdf_to_pdbqt_obabel(prep_executable, sdf_path, pdbqt_path)
        elif args.prep_backend == "meeko":
            sdf_to_pdbqt_meeko(prep_executable, sdf_path, pdbqt_path)
        else:
            raise ValueError(f"unsupported prep backend: {args.prep_backend}")
        if not args.prepare_only:
            dock_ligand(vina, args.config, pdbqt_path, docked_path, log_path, args.seed)
            scores = vina_scores(docked_path)
        else:
            scores = []
        return {
            "mol_id": ligand.mol_id,
            "status": "prepared" if args.prepare_only else "ok",
            "prep_backend": args.prep_backend,
            "best_score_kcal_mol": "" if not scores else f"{min(scores):.3f}",
            "poses": str(len(scores)),
            "message": "",
        }
    except Exception as error:
        return {
            "mol_id": ligand.mol_id,
            "status": "failed",
            "prep_backend": args.prep_backend,
            "best_score_kcal_mol": "",
            "poses": "0",
            "message": str(error).replace("\n", " ")[:300],
        }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--smi", type=Path, default=Path("ligand_list.smi"))
    parser.add_argument("--config", type=Path, default=Path("config.txt"))
    parser.add_argument("--out", type=Path, default=Path("dock_modern"))
    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--prep-backend", choices=["obabel", "meeko"], default="obabel")
    parser.add_argument("--obabel", default="obabel")
    parser.add_argument("--meeko", default="mk_prepare_ligand.py")
    parser.add_argument("--vina", default="vina")
    args = parser.parse_args()

    args.smi = args.smi.resolve()
    args.config = args.config.resolve()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)

    if args.prep_backend == "obabel":
        prep_executable = require_executable(args.obabel)
    else:
        prep_executable = require_executable(
            args.meeko,
            "Install or update Meeko in the docking environment, then retry: conda env update -f environment.yml",
        )
    vina = require_executable(args.vina) if not args.prepare_only else args.vina
    ligands = read_ligands(args.smi, args.limit)

    rows = [process_ligand(ligand, args, prep_executable, vina) for ligand in ligands]
    summary_path = args.out / "summary.csv"
    write_summary(rows, summary_path)

    print(f"wrote {summary_path}")
    for row in rows:
        score = row["best_score_kcal_mol"] or "-"
        print(f"{row['mol_id']}: {row['status']} score={score} poses={row['poses']}")


if __name__ == "__main__":
    main()
