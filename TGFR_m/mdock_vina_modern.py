#!/usr/bin/env python3
"""Run a small parallel AutoDock Vina campaign from a SMILES list.

This script is intentionally plain: each ligand becomes one independent
work item, every work item gets its own directory, and failures are recorded
in the final TSV instead of stopping the whole campaign.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path


VINA_SCORE_RE = re.compile(r"^REMARK VINA RESULT:\s+([-+]?\d+(?:\.\d+)?)")


@dataclass(frozen=True)
class Ligand:
    index: int
    mol_id: str
    smiles: str


@dataclass(frozen=True)
class JobConfig:
    vina: str
    obabel: str
    config_file: Path
    dock_dir: Path
    ph: float
    exhaustiveness: int | None
    skip_existing: bool
    backend: str


@dataclass(frozen=True)
class JobResult:
    index: int
    mol_id: str
    smiles: str
    status: str
    best_score: float | None
    work_dir: str
    docked_pdbqt: str
    elapsed_sec: float
    error: str


def parse_smi(path: Path, limit: int | None = None) -> list[Ligand]:
    ligands: list[Ligand] = []
    with path.open() as handle:
        for line_no, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            parts = stripped.split(maxsplit=1)
            if len(parts) != 2:
                raise ValueError(f"{path}:{line_no}: expected '<mol_id> <SMILES>'")
            mol_id, smiles = parts
            ligands.append(Ligand(len(ligands), mol_id, smiles))
            if limit is not None and len(ligands) >= limit:
                break
    return ligands


def run_command(cmd: list[str], cwd: Path, log_file: Path) -> None:
    with log_file.open("w") as log:
        completed = subprocess.run(
            cmd,
            cwd=cwd,
            stdout=log,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
    if completed.returncode != 0:
        raise RuntimeError(
            f"command failed with exit code {completed.returncode}: {' '.join(cmd)}"
        )


def prepare_ligand_with_obabel(
    ligand: Ligand, obabel: str, ph: float, work_dir: Path
) -> Path:
    smi_file = work_dir / "ligand.smi"
    pdbqt_file = work_dir / "ligand.pdbqt"
    smi_file.write_text(f"{ligand.smiles}\t{ligand.mol_id}\n")
    run_command(
        [
            obabel,
            "-ismi",
            str(smi_file.name),
            "-opdbqt",
            "-O",
            str(pdbqt_file.name),
            "--gen3d",
            "-p",
            str(ph),
        ],
        cwd=work_dir,
        log_file=work_dir / "obabel.log",
    )
    return pdbqt_file


def read_best_score(pdbqt_file: Path) -> float | None:
    if not pdbqt_file.exists():
        return None
    with pdbqt_file.open(errors="replace") as handle:
        for line in handle:
            match = VINA_SCORE_RE.match(line)
            if match:
                return float(match.group(1))
    return None


def run_ligand_job(ligand: Ligand, config: JobConfig) -> JobResult:
    started = time.monotonic()
    work_dir = config.dock_dir / ligand.mol_id
    docked_pdbqt = work_dir / "docked.pdbqt"
    work_dir.mkdir(parents=True, exist_ok=True)

    try:
        if config.skip_existing and docked_pdbqt.exists():
            score = read_best_score(docked_pdbqt)
            status = "ok" if score is not None else "failed"
            error = "" if score is not None else "existing docked.pdbqt has no score"
            return JobResult(
                ligand.index,
                ligand.mol_id,
                ligand.smiles,
                status,
                score,
                str(work_dir),
                str(docked_pdbqt),
                time.monotonic() - started,
                error,
            )

        ligand_pdbqt = prepare_ligand_with_obabel(
            ligand, config.obabel, config.ph, work_dir
        )

        vina_cmd = [
            config.vina,
            "--config",
            str(config.config_file),
            "--ligand",
            str(ligand_pdbqt),
            "--out",
            str(docked_pdbqt),
            "--cpu",
            "1",
        ]
        if config.exhaustiveness is not None:
            vina_cmd.extend(["--exhaustiveness", str(config.exhaustiveness)])
        run_command(vina_cmd, cwd=config.config_file.parent, log_file=work_dir / "vina.log")

        score = read_best_score(docked_pdbqt)
        if score is None:
            raise RuntimeError("docked.pdbqt was written but no Vina score was found")

        status = "ok"
        error = ""
    except Exception as exc:
        score = None
        status = "failed"
        error = str(exc)

    return JobResult(
        ligand.index,
        ligand.mol_id,
        ligand.smiles,
        status,
        score,
        str(work_dir),
        str(docked_pdbqt),
        time.monotonic() - started,
        error,
    )


def write_results(path: Path, results: list[JobResult]) -> None:
    results = sorted(results, key=lambda result: result.index)
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t")
        writer.writerow(
            [
                "mol_id",
                "smiles",
                "status",
                "best_score",
                "work_dir",
                "docked_pdbqt",
                "elapsed_sec",
                "error",
            ]
        )
        for result in results:
            writer.writerow(
                [
                    result.mol_id,
                    result.smiles,
                    result.status,
                    "" if result.best_score is None else f"{result.best_score:.3f}",
                    result.work_dir,
                    result.docked_pdbqt,
                    f"{result.elapsed_sec:.2f}",
                    result.error,
                ]
            )


def require_executable(name: str) -> None:
    if shutil.which(name) is None:
        raise SystemExit(
            f"Required executable not found: {name}\n"
            "Activate the docking environment first, for example:\n"
            "  conda activate docking"
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Parallel Vina docking from '<mol_id> <SMILES>' input."
    )
    parser.add_argument("--vina", default="vina", help="AutoDock Vina executable")
    parser.add_argument("--obabel", default="obabel", help="Open Babel executable")
    parser.add_argument("--config", required=True, type=Path, help="Vina config file")
    parser.add_argument("--smi", required=True, type=Path, help="SMILES list file")
    parser.add_argument("--dock-dir", default=Path("dock_parallel"), type=Path)
    parser.add_argument("--out", default=Path("dock_scores.tsv"), type=Path)
    parser.add_argument("--workers", default=4, type=int, help="parallel workers")
    parser.add_argument("--limit", type=int, help="run only the first N ligands")
    parser.add_argument("--ph", default=7.4, type=float, help="protonation pH for obabel")
    parser.add_argument(
        "--exhaustiveness",
        type=int,
        help="override exhaustiveness in the Vina config",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="reuse existing docked.pdbqt files when scores are present",
    )
    parser.add_argument(
        "--backend",
        choices=["thread", "process"],
        default="thread",
        help="worker backend; thread is best for subprocess-heavy local runs",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    require_executable(args.vina)
    require_executable(args.obabel)

    config_file = args.config.resolve()
    smi_file = args.smi.resolve()
    dock_dir = args.dock_dir.resolve()
    out_file = args.out.resolve()
    dock_dir.mkdir(parents=True, exist_ok=True)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    ligands = parse_smi(smi_file, limit=args.limit)
    if not ligands:
        raise SystemExit(f"No ligands found in {smi_file}")

    workers = max(1, min(args.workers, len(ligands), os.cpu_count() or 1))
    config = JobConfig(
        vina=args.vina,
        obabel=args.obabel,
        config_file=config_file,
        dock_dir=dock_dir,
        ph=args.ph,
        exhaustiveness=args.exhaustiveness,
        skip_existing=args.skip_existing,
        backend=args.backend,
    )

    print(f"Loaded {len(ligands)} ligands; running {workers} worker(s).", flush=True)
    results: list[JobResult] = []
    executor_class = (
        concurrent.futures.ThreadPoolExecutor
        if args.backend == "thread"
        else concurrent.futures.ProcessPoolExecutor
    )
    with executor_class(max_workers=workers) as executor:
        futures = {
            executor.submit(run_ligand_job, ligand, config): ligand for ligand in ligands
        }
        for future in concurrent.futures.as_completed(futures):
            result = future.result()
            results.append(result)
            score = "NA" if result.best_score is None else f"{result.best_score:.3f}"
            print(f"{result.status:6s} {result.mol_id:14s} score={score}", flush=True)

    write_results(out_file, results)
    ok_count = sum(result.status == "ok" for result in results)
    print(f"Wrote {out_file} ({ok_count}/{len(results)} succeeded).", flush=True)


if __name__ == "__main__":
    main()
