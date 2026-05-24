# docking_실습3.pdf 현대화 메모

## 대상 자료

- 원본: `material/docking_실습3.pdf`
- 핵심 실습 범위: 5-13쪽
- 주제: docking 자동화, ligand list 처리, 결과 분석, pharmacophore/interaction 분석

## 현대화 필요 여부

실습 부분은 상당한 현대화가 필요하다.

원본의 자동화 코드는 `qvina02`, `obabel`, `gen3d.py`, `pdb2pdbqt.py`, `pdbqt2pdb_ref.py`, PBI toolkit에 의존한다. 현재 macOS/ChimeraX 기반 실습에서는 이 조합을 그대로 재현하기 어렵고, 설치 난이도도 높다.

## 유지 가능한 내용

- `ligand_list.smi`를 입력으로 여러 ligand를 반복 docking하는 개념
- SMILES에서 3D ligand 구조를 만들고 docking input으로 변환하는 흐름
- docking 결과를 ligand별로 저장하는 자동화 구조
- score와 pose를 모아 비교하는 결과 분석 개념
- pharmacophore나 interaction feature로 pose를 후처리하는 아이디어

## 현대화해야 하는 내용

### 5쪽: bash 자동화

기존 핵심 의존성:

```text
obabel -:$smi -p7.4 -osmi
gen3d.py
pdb2pdbqt.py
qvina02
pdbqt2pdb_ref.py
```

현대화 방향:

```text
SMILES 읽기
→ RDKit 또는 Open Babel로 3D 구조 생성
→ Meeko로 ligand PDBQT 생성
→ vina 실행
→ 결과 PDBQT 저장
```

수업용으로는 bash보다 Python 자동화가 관리하기 쉽다.

### 6쪽: ligand_list.smi

입력 파일은 유지 가능하다.

```text
CHEMBL519948 Cc4cccc(c1nc(N)sc1c3ccc2nccnc2c3)n4
CHEMBL480742 Cc4nc(c1nc(N)[nH]c1c3ccc2nccnc2c3)ccc4F
CHEMBL341280 Brc4cccc(c1[nH]ncc1c2ccnc3ccccc23)n4
CHEMBL517068 CC(=O)Nc4nc(c1ccc(F)c(C)n1)c(c3ccc2ncnn2c3)[nH]4
```

단, 자동화 실습에서는 먼저 1-4개 ligand만 처리한다. 실패 원인을 추적하기 쉬운 작은 규모가 좋다.

### 7-8쪽: Python 자동화

기존 `dock_vina.py`는 PBI toolkit과 Open Babel Python binding에 묶여 있다.

현대화된 Python 스크립트의 역할:

```text
1. ligand_list.smi 읽기
2. ligand별 작업 폴더 생성
3. 3D 구조 생성
4. PDBQT 생성
5. vina 실행
6. 결과 PDBQT의 `REMARK VINA RESULT`에서 score 추출
7. CSV/TSV 결과표 저장
```

실행 예시는 다음처럼 바꾼다.

```bash
python dock_vina_modern.py \
  --vina vina \
  --config config.txt \
  --smi ligand_list.smi \
  --out dock_modern
```

### 9쪽: docking 결과 분석

기존:

```bash
pymol pdb/3HMMA_receptor_HOH.pdb pdb/3HMMA_855.pdb dock/dock_*.pdb
```

현대화:

```text
ChimeraX에서 receptor, reference ligand, docked PDBQT 결과를 함께 연다.
```

예시:

```text
open pdb/3HMMA_receptor_HOH.pdb
open pdb/3HMMA_855.pdb
open dock_modern/dock_CHEMBL519948.pdbqt
```

### 10쪽: 결과 분석 자동화

SMARTS/pharmacophore 개념은 유지 가능하다.

다만 `find_pharmacophore_pdb.py`, `pharmacophore.py`는 구체적인 환경 의존성을 확인한 뒤 사용한다. 현대화 시에는 RDKit SMARTS matching으로 대체하는 방향이 적합하다.

### 12쪽: interaction 분석

PyMOL 중심 클릭 흐름은 ChimeraX 중심으로 바꾼다.

ChimeraX에서 확인할 항목:

```text
ligand 주변 residue
hydrogen bond 후보
clash/contact
water molecule 보존 여부
reference pose와 docked pose의 방향 차이
```

### 13쪽: DUD-E TGFR1 예시

결과표는 개념 설명으로 유지 가능하다.

주의 문구를 추가한다.

```text
대규모 benchmark 결과는 전처리, protonation, water 처리, decoy 구성, Vina 버전에 따라 달라질 수 있다.
본 로컬 실습의 목적은 benchmark 재현이 아니라 workflow 이해이다.
```

## 권장 현대화 실습 흐름

```text
1. ligand_list.smi에서 1-4개 ligand 읽기
2. 각 ligand를 3D 구조로 변환
3. ligand PDBQT 생성
4. config.txt와 receptor PDBQT를 사용해 vina 실행
5. ligand별 docked PDBQT 저장
6. 결과 PDBQT에서 best score 추출
7. ChimeraX에서 상위 pose를 reference ligand와 비교
```

## 학생에게 강조할 점

- 자동화의 핵심은 도구 이름이 아니라 반복 가능한 입출력 흐름이다.
- ligand 준비 단계의 실패가 docking 실패보다 더 흔하다.
- SMILES에서 3D 구조를 만들 때 protonation/tautomer 상태가 결과에 영향을 준다.
- score 정렬 후에도 반드시 구조적으로 pose를 확인해야 한다.
