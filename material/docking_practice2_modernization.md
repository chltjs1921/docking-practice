# docking_실습2.pdf 현대화 메모

## 대상 자료

- 원본: `material/docking_실습2.pdf`
- 핵심 실습 범위: 4-7쪽
- 주제: PDBQT 포맷, PDB to PDBQT 변환, 3D ligand 생성, RMSD 계산

## 현대화 필요 여부

부분 현대화가 필요하다.

PDBQT 포맷 설명과 RMSD 계산 개념은 여전히 유효하다. 다만 AutoDockTools 기반 변환과 일부 오래된 스크립트 의존성은 현재 실습 환경에서 그대로 쓰기 어렵다.

## 유지 가능한 내용

- PDB와 PDBQT 포맷 비교
- PDBQT의 ROOT, BRANCH 구조 설명
- rotatable bond와 torsion search 개념
- 극성 수소 중심의 docking 입력 포맷 설명
- reference ligand와 docked ligand 사이의 RMSD 계산 개념
- 제공된 예제 파일을 직접 열어 비교하는 실습

## 현대화해야 하는 내용

### 4쪽

기존 항목:

```text
pdb를 pdbqt로 변환 (AutoDock Tools)
SMILES로부터 openbabel을 이용하여 분자 3D 구조 생성
reference pdb를 이용하여 pdbqt를 pdb로 변환하는 코드 작성
```

현대화 방향:

```text
제공된 PDBQT 파일을 먼저 관찰한다.
PDBQT 변환은 확장 실습에서 Meeko/Open Babel/RDKit 기반으로 다룬다.
PDBQT to PDB 복원은 시각화 목적일 때만 수행하고, 가능하면 ChimeraX에서 PDBQT를 직접 확인한다.
```

### 5쪽

파일 목록은 유지 가능하다.

```text
pdb/3HMMA_855.pdb
pdb/3HMMA_855.pdbqt
pdb/3HMMA_receptor_HOH.pdb
pdb/3HMMA_receptor_HOH.pdbqt
```

현대화된 실습에서는 먼저 텍스트 에디터나 터미널로 두 포맷을 비교한다.

예시:

```bash
head -40 pdb/3HMMA_855.pdb
head -40 pdb/3HMMA_855.pdbqt
```

### 6쪽

PDBQT 포맷 특징 설명은 유지한다.

보충 설명을 추가한다.

```text
PDBQT는 일반적인 구조 저장 포맷이라기보다 docking search를 위한 계산용 포맷이다.
원자 좌표, AutoDock atom type, partial charge, rotatable bond tree 정보가 포함된다.
일반적인 결합 정보 복원이나 그림용 구조 파일로는 PDB/SDF/MOL2가 더 편하다.
```

### 7쪽

Jupyter notebook 실습은 유지할 수 있지만, 환경 의존성을 줄이기 위해 각 notebook의 역할을 명확히 나눈다.

```text
exercise 1_gen3d.ipynb
- SMILES에서 3D 구조를 만드는 개념 확인
- 현대화 시 RDKit 또는 Open Babel 중 하나로 통일

exercise 2_pdbqt2pdb.ipynb
- PDBQT 결과를 PDB처럼 관찰하기 위한 변환 개념 확인
- 필수 실습이 아니라 보조 실습으로 낮춤

exercise 3_ligand_rmsd.ipynb
- reference ligand와 docked ligand의 좌표 비교
- docking 결과 해석 실습으로 유지
```

## 권장 현대화 실습 흐름

```text
1. PDB와 PDBQT 파일을 텍스트로 비교
2. PDBQT의 ROOT/BRANCH/TORSDOF 위치 확인
3. ChimeraX에서 PDB ligand와 PDBQT ligand를 각각 열어 시각적으로 비교
4. reference ligand와 docked pose의 RMSD 계산 개념 설명
5. 변환 도구는 본 실습에서는 제공 파일 사용, 확장 실습에서 Meeko 기반으로 소개
```

## 구현된 현대화 실습 파일

현대화 실습은 `exercise/practice2/README.md`에서 바로 따라 할 수 있게 구성했다.

```text
exercise/practice2/README.md
- 실습 순서와 ChimeraX 확인 명령

exercise/practice2/inspect_pdbqt.py
- PDBQT atom 수, model 수, BRANCH, TORSDOF, AutoDock atom type, partial charge 범위 확인

exercise/practice2/pdbqt_to_pdb.py
- PDBQT의 특정 model을 시각화 보조용 PDB로 추출

exercise/practice2/ligand_rmsd.py
- reference PDB와 docked PDBQT pose들의 heavy-atom RMSD 계산
```

검증 예시:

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

현재 예제의 best pose는 reference ligand 대비 heavy-atom RMSD가 약 `0.246 Å`로 계산된다.

## 학생에게 강조할 점

- PDBQT는 시각화를 위한 최종 구조 포맷이 아니라 docking 계산용 포맷이다.
- PDBQT에는 일반적인 PDB의 CONECT 정보가 충분히 보존되지 않을 수 있다.
- docking pose 비교에서는 score뿐 아니라 reference pose와의 위치/방향/RMSD도 중요하다.
- 변환 도구가 바뀌면 수소, charge, tautomer/protonation 상태가 달라질 수 있다.
