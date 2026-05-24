# Practice 3: Docking Automation

이 실습은 원본 `docking_실습3.pdf`의 자동 docking 흐름을 현재 macOS/conda 환경에서 작게 재현하는 버전이다.
핵심은 특정 도구 이름을 외우는 것이 아니라, ligand 목록을 반복 가능한 입출력 흐름으로 처리하는 것이다.

## 1. 환경 확인

기본 Python이 아니라 `docking` conda 환경에서 실행한다.

```bash
cd /Users/eunwoo/workspace/laidd/docking/exercise/practice3
conda activate docking
python -c "import rdkit; print('rdkit ok')"
obabel -V
vina --version
```

현재 실습 스크립트는 RDKit으로 3D SDF를 만들고, ligand PDBQT 준비 단계는 Open Babel 또는 Meeko 중 하나를 선택한다. Meeko를 쓰려면 환경에 `mk_prepare_ligand.py`가 있어야 한다.
Meeko `0.6.0`은 parameter 파일 누락 문제가 재현될 수 있어서 `environment.yml`에서는 `meeko>=0.6.1`로 제한한다.

Meeko가 없다면 저장소 루트에서 환경을 업데이트한다.

```bash
cd /Users/eunwoo/workspace/laidd/docking
conda env update -f environment.yml
```

## 2. Ligand 목록 보기

```bash
cat ligand_list.smi
```

각 줄은 `ligand_id SMILES` 형식이다. 처음에는 1-2개만 처리하는 편이 좋다. ligand 준비 단계에서 실패가 나는지, docking 단계에서 실패가 나는지 분리해서 보기 쉽다.

## 3. 3D 구조와 PDBQT만 준비

```bash
python dock_vina_modern.py --limit 2 --prepare-only
```

Meeko가 설치되어 있다면:

```bash
python dock_vina_modern.py --limit 2 --prepare-only --prep-backend meeko
```

생성물:

- `dock_modern/<ligand_id>/<ligand_id>.sdf`
- `dock_modern/<ligand_id>/<ligand_id>.pdbqt`
- `dock_modern/summary.csv`

## 4. Vina docking 실행

```bash
python dock_vina_modern.py --limit 2
```

Meeko backend로 docking까지 실행:

```bash
python dock_vina_modern.py --limit 2 --prep-backend meeko --out dock_meeko
```

Open Babel 결과와 비교하려면 출력 폴더를 분리한다.

```bash
python dock_vina_modern.py --limit 2 --prep-backend obabel --out dock_obabel
python dock_vina_modern.py --limit 2 --prep-backend meeko --out dock_meeko
python compare_summaries.py dock_obabel/summary.csv dock_meeko/summary.csv
```

생성물:

- `dock_modern/<ligand_id>/dock_<ligand_id>.pdbqt`
- `dock_modern/<ligand_id>/vina.log`
- `dock_modern/summary.csv`

`summary.csv`에는 ligand별 성공 여부, ligand preparation backend, best score, pose 수가 기록된다. score는 선별의 시작점일 뿐이고, 상위 pose는 반드시 구조로 확인해야 한다.
스크립트는 기본 seed를 고정하지만, Vina score는 소프트웨어 버전과 CPU 설정에 따라 조금 달라질 수 있다.

## 5. ChimeraX에서 pose 확인

ChimeraX 명령창에서:

```text
open /Users/eunwoo/workspace/laidd/docking/exercise/pdb/3HMMA_receptor_HOH.pdb
open /Users/eunwoo/workspace/laidd/docking/exercise/pdb/3HMMA_855.pdb
open /Users/eunwoo/workspace/laidd/docking/exercise/practice3/dock_modern/CHEMBL519948/dock_CHEMBL519948.pdbqt
```

확인할 것:

- reference ligand와 docked pose가 같은 binding site에 있는가
- score가 좋은 pose가 구조적으로도 그럴듯한가
- ligand 주변 residue, hydrogen bond 후보, clash/contact가 어떻게 보이는가

## 6. 원본 실습과 달라진 점

원본의 `qvina02`, PBI toolkit, PyMOL 중심 흐름은 설치와 재현이 어렵다. 이 버전은 `rdkit`, `obabel` 또는 `meeko`, `vina`, ChimeraX 중심으로 줄였다.
대규모 benchmark 재현이 아니라, 자동화 workflow와 결과 해석 습관을 익히는 것이 목표다.
