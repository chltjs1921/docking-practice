# Practice 2: PDBQT, 3D ligand, RMSD

이 실습은 원본 `docking_실습2.pdf`의 핵심만 현재 환경에 맞게 줄인 버전이다.
먼저 제공된 PDB/PDBQT 파일을 관찰하고, PDBQT가 docking 계산용 포맷이라는 점을 확인한다.

## 1. PDB와 PDBQT 비교

```bash
cd /Users/eunwoo/workspace/laidd/docking
head -40 exercise/pdb/3HMMA_855.pdb
head -40 exercise/pdb/3HMMA_855.pdbqt
python exercise/practice2/inspect_pdbqt.py exercise/pdb/3HMMA_855.pdbqt
```

확인할 것:

- PDB에는 원자 좌표와 `CONECT` 결합 정보가 있다.
- PDBQT에는 AutoDock atom type, partial charge, `ROOT/BRANCH`, `TORSDOF`가 있다.
- PDBQT는 일반적인 구조 저장용 파일이라기보다 Vina search를 위한 입력 파일이다.

## 2. Docked pose 요약

```bash
python exercise/practice2/inspect_pdbqt.py exercise/manual_dock_3HMMA_855.pdbqt
```

`REMARK VINA RESULT` 줄은 각 pose의 score를 담고 있다. 점수만 보지 말고 pose가 reference ligand와 비슷한 위치에 놓였는지도 함께 확인한다.

## 3. PDBQT를 보기용 PDB로 추출

```bash
python exercise/practice2/pdbqt_to_pdb.py \
  exercise/manual_dock_3HMMA_855.pdbqt \
  exercise/practice2/manual_dock_3HMMA_855_model1.pdb \
  --model 1
```

이 파일은 시각화 보조용이다. PDBQT의 charge, AutoDock atom type, torsion tree 정보는 보존하지 않는다.

ChimeraX에서 열기:

```text
open /Users/eunwoo/workspace/laidd/docking/exercise/pdb/3HMMA_receptor_HOH.pdb
open /Users/eunwoo/workspace/laidd/docking/exercise/pdb/3HMMA_855.pdb
open /Users/eunwoo/workspace/laidd/docking/exercise/practice2/manual_dock_3HMMA_855_model1.pdb
```

## 4. Reference pose와 docked pose RMSD

```bash
python exercise/practice2/ligand_rmsd.py \
  exercise/pdb/3HMMA_855.pdb \
  exercise/manual_dock_3HMMA_855.pdbqt
```

이 스크립트는 heavy atom을 원자 이름으로 맞춘 뒤, 같은 receptor 좌표계에서 직접 RMSD를 계산한다. Redocking 결과 해석에서는 이 값이 작을수록 reference pose에 가까운 pose로 볼 수 있다.

## 5. 확장: SMILES에서 3D ligand 생성

`rdkit/openbabel`은 기본 Python이 아니라 conda `docking` 환경에서 사용한다.

```bash
conda activate docking
obabel -:"Cc1cccc(n1)c1nc(c2ccccc2n1)Nc1ccncc1" --gen3D -opdb -O exercise/practice2/M855_gen3d.pdb
```

3D 생성 결과는 도구와 protonation 상태에 따라 달라질 수 있다. 본 실습에서는 변환 도구의 세부 차이보다 `입력 포맷이 docking 결과에 영향을 줄 수 있다`는 점을 이해하는 데 초점을 둔다.
