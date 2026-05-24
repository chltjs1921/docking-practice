# docking_실습1.pdf 현대화 메모

## 대상 자료

- 원본: `material/docking_실습1.pdf`
- 핵심 실습 범위: 13-21쪽
- 주제: Chimera GUI를 이용한 AutoDock Vina docking 실행 및 결과 확인

## 현대화 필요 여부

실습 부분은 현대화가 필요하다.

원본 자료는 UCSF Chimera 1.x의 AutoDock Vina GUI를 전제로 한다. 현재 권장되는 UCSF ChimeraX에는 AutoDock Vina docking 계산을 직접 실행하는 GUI가 없으므로, 해당 클릭 경로는 그대로 재현하기 어렵다.

## 유지 가능한 내용

- receptor와 ligand를 함께 열어 binding pocket을 관찰하는 흐름
- docking box 중심과 크기를 지정하는 개념
- Vina 결과 pose와 score를 해석하는 개념
- PDBQT가 AutoDock 계열 docking 입력/출력 포맷이라는 설명
- reference ligand pose와 docked pose를 비교하는 실습 목표

## 현대화해야 하는 내용

### 13쪽

기존의 `Chimera (GUI)` 표현을 `ChimeraX + AutoDock Vina`로 교체한다.

ChimeraX에서 열 파일:

```text
pdb/3HMMA_receptor_HOH.pdb
pdb/3HMMA_855.pdb
```

ChimeraX command line 예시:

```text
open pdb/3HMMA_receptor_HOH.pdb
open pdb/3HMMA_855.pdb
```

### 14-15쪽

삭제 또는 교체가 필요하다.

기존:

```text
Tools > Surface/Binding Analysis > AutoDock Vina
```

현대화:

```text
ChimeraX에서는 Vina 실행 GUI를 사용하지 않는다.
Docking box와 receptor는 config.txt에 지정하고,
실제 docking 계산은 터미널에서 vina 명령으로 실행한다.
```

### 16쪽

기존의 Chimera GUI 결과창 확인 흐름을 터미널 실행 후 ChimeraX 분석 흐름으로 바꾼다.

```bash
cd docking_exercise_matrial/TGFR1_test

vina \
  --config config.txt \
  --ligand pdb/3HMMA_855.pdbqt \
  --out dock_3HMMA_855.pdbqt
```

### 17쪽

Chimera GUI가 자동 생성하는 파일 목록 대신, 현재 실습에서 생성/사용할 파일 목록으로 교체한다.

```text
config.txt
pdb/3HMMA_receptor_HOH.pdbqt
pdb/3HMMA_855.pdbqt
dock_3HMMA_855.pdbqt
터미널 출력 score 표
```

참고: 이 실습 환경의 AutoDock Vina 1.2.5는 `--log` 옵션을 지원하지 않는다. score는 터미널 출력과 결과 PDBQT의 `REMARK VINA RESULT` 줄에서 확인한다.

### 18쪽

`prepare_receptor4.py`, `prepare_ligand4.py`, `pdb2pdbqt.py`는 구식 환경 의존성이 크므로 본 실습에서는 제공된 PDBQT를 우선 사용한다.

확장 실습에서만 Meeko/Open Babel 기반 전처리를 소개한다.

### 19쪽

`config.txt` 설명은 유지 가능하다. 단, Chimera GUI 설정값이 아니라 Vina CLI 입력 설정 파일로 설명한다.

### 20쪽

기존 `qvina02` 실행 예시는 `vina`로 교체한다.

```bash
vina \
  --config config.txt \
  --ligand pdb/3HMMA_855.pdbqt \
  --out dock_3HMMA_855.pdbqt
```

### 21쪽

PyMOL 중심 확인을 ChimeraX 중심 확인으로 교체한다.

```text
open pdb/3HMMA_receptor_HOH.pdb
open pdb/3HMMA_855.pdb
open dock_3HMMA_855.pdbqt
```

## 권장 현대화 실습 흐름

```text
1. ChimeraX에서 receptor와 reference ligand 열기
2. reference ligand가 binding pocket 안에 놓인 위치 확인
3. config.txt의 center_x/y/z, size_x/y/z 값 확인
4. ChimeraX에서 docking box를 시각화해 reference ligand가 안에 들어가는지 확인
5. 제공된 PDBQT 파일로 Vina 실행
6. dock_3HMMA_855.pdbqt 생성
7. ChimeraX에서 receptor + reference ligand + docked pose 비교
8. score와 pose를 함께 해석
```

## Docking Box 시각화

ChimeraX의 기존 AutoDock Vina GUI가 사라졌기 때문에, `config.txt`의 box를 직접 시각화하려면 BILD 파일을 만들어 연다. BILD의 `.box`는 두 꼭짓점 좌표로 직육면체를 그린다.

`config.txt` 값:

```text
center_x=17.994
center_y=68.852
center_z=7.446
size_x=26.718
size_y=19.984
size_z=22.033
```

두 꼭짓점 계산:

```text
x_min = center_x - size_x / 2 = 4.635
x_max = center_x + size_x / 2 = 31.353

y_min = center_y - size_y / 2 = 58.860
y_max = center_y + size_y / 2 = 78.844

z_min = center_z - size_z / 2 = -3.571
z_max = center_z + size_z / 2 = 18.463
```

`exercise/tgfr1_vina_box.bild` 예시:

```text
.comment Vina search box from exercise/config.txt
.color 0.0 0.45 1.0
.transparency 0.75
.box 4.635 58.860 -3.571 31.353 78.844 18.463
```

ChimeraX에서 열기:

```text
open /Users/eunwoo/workspace/laidd/docking/exercise/pdb/3HMMA_receptor_HOH.pdb
open /Users/eunwoo/workspace/laidd/docking/exercise/pdb/3HMMA_855.pdb
open /Users/eunwoo/workspace/laidd/docking/exercise/tgfr1_vina_box.bild
```

확인할 점:

```text
1. reference ligand 전체가 box 안에 들어가는가?
2. ligand 주변 binding pocket residue가 충분히 포함되는가?
3. box가 너무 커서 관련 없는 pocket이나 표면을 많이 포함하지는 않는가?
```

이번 예제의 box는 작은 ligand 하나 기준으로는 넉넉한 편이다. 교육용 redocking 실습에서는 ligand가 box 밖으로 나가는 문제를 피하려고 약간 크게 잡는 경우가 있다.

## 학생에게 강조할 점

- ChimeraX는 docking 계산기가 아니라 구조 확인과 결과 분석 도구로 사용한다.
- 실제 docking engine은 AutoDock Vina이다.
- PDB 파일은 시각화와 구조 확인에 편하고, PDBQT 파일은 docking 계산에 필요하다.
- score가 가장 좋은 pose가 항상 생물학적으로 가장 타당한 pose는 아니다.
- Docking box는 “어디를 탐색할지”를 정하는 실험 설계 요소이다.
