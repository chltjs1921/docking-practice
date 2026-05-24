# Docking Practice Sandbox

This repository is a small learning sandbox for molecular docking practice.
It modernizes the original docking practice materials into a reproducible
conda-based workflow using ChimeraX, AutoDock Vina, RDKit, Open Babel, and
Meeko where appropriate.

The goal is not to build a production virtual-screening platform. The goal is
to understand the docking workflow with small, reproducible examples.

## Repository Map

```text
ENVIRONMENT.md
  Conda environment setup and quick checks.

environment.yml
  Docking environment definition.

exercise/
  Small modernized practice files.

exercise/practice2/
  PDB/PDBQT inspection, PDBQT-to-PDB helper, and ligand RMSD calculation.

exercise/practice3/
  SMILES -> 3D ligand -> PDBQT -> Vina docking automation.

TGFR_m/
  Practice 4 style parallel docking example.

material/
  Original PDFs and modernization notes.

docking_exercise_matrial/
  Original/unpacked teaching materials and legacy helper packages.
```

## Recommended Environment

On macOS or Linux:

```bash
conda env create -f environment.yml
conda activate docking
```

If the environment already exists:

```bash
conda env update -f environment.yml --prune
conda activate docking
```

Quick check:

```bash
vina --version
obabel -V
python -c "import numpy, rdkit, pdbfixer; from openbabel import pybel; import pbi; print('docking env ok')"
```

## Windows Notes

Windows is possible, but the recommended path is **WSL2 + Ubuntu + conda**.
This keeps the command-line workflow close to macOS/Linux and avoids many
package and path issues.

Recommended Windows setup:

```text
Windows
-> WSL2 Ubuntu
-> conda environment from environment.yml
-> ChimeraX on Windows for visualization
```

Run docking commands inside WSL2. Open the generated PDB/PDBQT files in the
Windows ChimeraX app for visual inspection.

Pure Windows conda may work for some pieces, but it is less predictable for
chemistry tooling such as Open Babel, Meeko, AutoDockTools-derived utilities,
and command-line path handling. The bundled Windows Vina executable in the
original materials is kept as legacy teaching material; the modernized workflow
uses the conda `vina` package.

## Practice 1

Practice 1 is mainly about opening receptor/ligand structures, understanding
the docking box, running a small Vina job, and comparing the docked pose with a
reference ligand.

The original material used the old UCSF Chimera AutoDock Vina GUI. In this
modernized workflow:

```text
ChimeraX is used for visualization.
AutoDock Vina is run from the terminal.
```

Example Vina command:

```bash
vina \
  --config docking_exercise_matrial/TGFR1_test/config.txt \
  --ligand docking_exercise_matrial/TGFR1_test/pdb/3HMMA_855.pdbqt \
  --out docking_exercise_matrial/TGFR1_test/dock_3HMMA_855.pdbqt
```

Files to open in ChimeraX:

```text
docking_exercise_matrial/TGFR1_test/pdb/3HMMA_receptor_HOH.pdb
docking_exercise_matrial/TGFR1_test/pdb/3HMMA_855.pdb
docking_exercise_matrial/TGFR1_test/dock_3HMMA_855.pdbqt
```

On Windows, run the Vina command in WSL2 and open the result from ChimeraX on
Windows.

## Practice 2

Practice 2 is comparatively Windows-friendly because it mostly inspects files
and runs small Python scripts.

From the repository root:

```bash
python exercise/practice2/inspect_pdbqt.py exercise/pdb/3HMMA_855.pdbqt

python exercise/practice2/pdbqt_to_pdb.py \
  exercise/manual_dock_3HMMA_855.pdbqt \
  exercise/practice2/manual_dock_3HMMA_855_model1.pdb \
  --model 1

python exercise/practice2/ligand_rmsd.py \
  exercise/pdb/3HMMA_855.pdb \
  exercise/manual_dock_3HMMA_855.pdbqt
```

The key concept is that PDBQT is a docking input/output format, not a general
purpose structure format. It includes AutoDock atom types, partial charges, and
torsion-tree information used by Vina.

## Practice 3

Practice 3 automates a small ligand list:

```text
ligand_list.smi
-> RDKit 3D SDF
-> ligand PDBQT
-> Vina docked PDBQT
-> summary.csv
```

Example:

```bash
cd exercise/practice3
python dock_vina_modern.py --limit 2 --prepare-only
python dock_vina_modern.py --limit 2
```

## Practice 4

Practice 4 extends Practice 3 by processing independent ligands in parallel.

Example smoke test:

```bash
python TGFR_m/mdock_vina_modern.py \
  --config TGFR_m/config.txt \
  --smi TGFR_m/ligand_list.smi \
  --limit 4 \
  --dock-dir TGFR_m/dock_parallel \
  --out TGFR_m/dock_scores.tsv \
  --workers 4
```

Start with a small ligand count before increasing `--workers` or running a
larger campaign.
