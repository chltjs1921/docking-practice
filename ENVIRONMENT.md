# Docking conda environment

This project uses a conda environment because the docking tools depend on
compiled chemistry packages.

## Create the environment

From the project root:

```bash
conda env create -f environment.yml
conda activate docking
```

If the environment already exists:

```bash
conda env update -f environment.yml --prune
conda activate docking
```

## Quick check

```bash
vina --version
obabel -V
python -c "import numpy, rdkit, pdbfixer; from openbabel import pybel; import pbi; print('docking env ok')"
```

## Notes

- `vina` provides the AutoDock Vina command-line program.
- `openbabel` provides both `obabel` and the Python `openbabel.pybel` module.
- `pbi` and `AutoDockTools_py3` are installed from the local exercise folders in
  editable mode so the included scripts can import them directly.
- The older bundled Windows `vina_1.2.3_windows_x86_64.exe` is not used on macOS;
  the conda `vina` package supplies the compatible local executable.
