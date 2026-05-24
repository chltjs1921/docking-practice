# Docking Campaign 자동화 방법론

이 문서는 작은 docking 실습에서 만든 자동화 방식을 다른 서버 도킹 프로젝트에 옮길 때 참고하기 위한 가이드다.
핵심은 특정 스크립트를 그대로 복사하는 것이 아니라, 반복 가능한 입력/출력 규칙과 검증 단계를 프로젝트에 심는 것이다.

## 핵심 아이디어

도킹 자동화는 사람이 ligand마다 반복하던 작업을 코드로 고정하는 것이다.

```text
ligand_list.smi 읽기
-> ligand별 3D 구조 생성
-> ligand PDBQT 생성
-> Vina 실행
-> docking pose 저장
-> score 추출
-> summary.csv 생성
```

다른 target에 적용할 때 바꾸는 것은 보통 세 가지다.

```text
receptor PDBQT
Vina config box
ligand list
```

workflow 자체는 target이 바뀌어도 유지한다.

## 권장 프로젝트 구조

```text
project/
  receptor/
    target.pdbqt
    target.pdb
    reference_ligand.pdb
  inputs/
    ligand_list.smi
    config.txt
  scripts/
    dock_vina_modern.py
    split_ligands.py
    merge_summaries.py
    select_hits.py
  runs/
    run_001/
      summary.csv
      CHEMBL519948/
        CHEMBL519948.sdf
        CHEMBL519948.pdbqt
        dock_CHEMBL519948.pdbqt
        vina.log
```

실행 결과는 `runs/run_001`처럼 run 단위로 분리한다.
나중에 receptor, config, ligand list, tool version이 바뀌었을 때 결과를 섞지 않기 위해서다.

## 입력 파일 규칙

### ligand list

`ligand_list.smi`는 한 줄에 ligand ID와 SMILES를 둔다.

```text
CHEMBL519948 Cc4cccc(c1nc(N)sc1c3ccc2nccnc2c3)n4
CHEMBL480742 Cc4nc(c1nc(N)[nH]c1c3ccc2nccnc2c3)ccc4F
```

주의할 점:

- ligand ID는 파일명으로 쓰기 쉬운 문자열로 둔다.
- 공백, 슬래시, 괄호 같은 문자는 피한다.
- 같은 ID가 중복되지 않게 한다.
- 처음부터 1K 전체를 돌리지 말고 일부만 테스트한다.

### Vina config

`config.txt`는 receptor와 docking box를 명시한다.

```text
receptor=../receptor/target.pdbqt
center_x=17.994
center_y=68.852
center_z=7.446
size_x=26.718
size_y=19.984
size_z=22.033
cpu=4
num_modes=5
exhaustiveness=8
```

receptor가 바뀌면 box center와 size도 반드시 다시 확인한다.
가장 흔한 실수는 receptor만 바꾸고 box는 예전 target 값을 그대로 쓰는 것이다.

## 실행 단계

### 1. Smoke test

처음에는 10개 이하 ligand만 돌린다.

```bash
python scripts/dock_vina_modern.py \
  --smi inputs/ligand_list.smi \
  --config inputs/config.txt \
  --out runs/run_001_smoke \
  --prep-backend meeko \
  --limit 10
```

확인할 것:

- receptor 경로가 맞는가
- config box가 binding site를 포함하는가
- ligand PDBQT 생성이 되는가
- Vina가 정상 종료되는가
- `summary.csv`에 실패 ligand가 기록되는가

### 2. Small batch

Smoke test가 통과하면 100개 정도로 실패율과 속도를 본다.

```bash
python scripts/dock_vina_modern.py \
  --smi inputs/ligand_list.smi \
  --config inputs/config.txt \
  --out runs/run_001_batch100 \
  --prep-backend meeko \
  --limit 100
```

여기서 ligand preparation 실패가 많이 나오면 SMILES 품질, salt 제거, protonation, tautomer 처리를 먼저 점검한다.

### 3. Local parallel run

Practice 4의 핵심은 Practice 3에서 만든 자동화 흐름을 여러 worker가 나눠 실행하는 것이다.
도킹 방법 자체가 바뀌는 것이 아니라, ligand별 독립 작업을 병렬로 처리해서 처리량을 늘린다.

```text
Practice 3: ligand를 하나씩 자동 처리
Practice 4: 같은 자동 처리 작업을 여러 worker가 동시에 처리
```

로컬 Mac이나 작은 서버에서는 먼저 한 머신 안에서 worker 수만 늘려본다.

```bash
python scripts/mdock_vina_modern.py \
  --vina vina \
  --config inputs/config.txt \
  --smi inputs/ligand_list.smi \
  --dock-dir runs/run_001_parallel \
  --out runs/run_001_parallel/summary.tsv \
  --workers 4 \
  --limit 100
```

worker 수는 보통 물리 CPU 코어 수보다 작거나 같게 시작한다.
각 Vina job이 내부적으로 CPU를 여러 개 쓰도록 설정되어 있다면, worker 수와 Vina `cpu` 값을 동시에 크게 잡지 않는다.

권장 확인 순서:

```text
1. --workers 1 로 Practice 3과 같은 결과 흐름인지 확인
2. --workers 2 또는 4 로 늘려 실행 시간과 실패율 확인
3. ligand별 work directory와 vina.log가 남는지 확인
4. 실패 ligand도 summary.tsv에 status=failed로 기록되는지 확인
5. 상위 score pose를 ChimeraX에서 reference ligand와 비교
```

이 repo에서 검증한 Practice 4 smoke test는 다음과 같다.

```bash
conda run -n docking python TGFR_m/mdock_vina_modern.py \
  --config TGFR_m/config.txt \
  --smi TGFR_m/ligand_list.smi \
  --limit 4 \
  --dock-dir TGFR_m/dock_parallel \
  --out TGFR_m/dock_scores.tsv \
  --workers 4
```

예상 출력 형태:

```text
Loaded 4 ligands; running 4 worker(s).
ok     CHEMBL341280   score=-10.851
ok     CHEMBL519948   score=-9.878
ok     CHEMBL480742   score=-10.988
ok     CHEMBL517068   score=-9.889
Wrote TGFR_m/dock_scores.tsv (4/4 succeeded).
```

Vina는 확률적 탐색을 사용하므로 score는 실행마다 조금 달라질 수 있다.

### 4. Full campaign

1K 이상이면 ligand list를 여러 조각으로 나눠 병렬 실행하는 편이 좋다.

```text
inputs/parts/ligands_001.smi -> runs/run_001_part_001
inputs/parts/ligands_002.smi -> runs/run_001_part_002
inputs/parts/ligands_003.smi -> runs/run_001_part_003
```

각 part는 독립적으로 실행하고, 끝난 뒤 `summary.csv`를 합친다.
Practice 4의 local parallel run은 여기서 각 part 내부의 실행 엔진으로도 사용할 수 있다.

```text
part 분할: 여러 서버나 여러 batch job으로 나누는 단위
worker 병렬화: 한 part 안에서 ligand를 동시에 처리하는 단위
```

## 결과 파일 규칙

각 ligand 폴더에는 최소한 다음 파일을 남긴다.

```text
LIGAND_ID.sdf
LIGAND_ID.pdbqt
dock_LIGAND_ID.pdbqt
vina.log
```

상위 폴더에는 `summary.csv`를 둔다.

```text
mol_id,status,prep_backend,best_score_kcal_mol,poses,message
CHEMBL519948,ok,meeko,-10.080,5,
CHEMBL480742,ok,meeko,-10.740,5,
```

실패한 ligand도 삭제하지 말고 `status=failed`로 기록한다.
대규모 실행에서는 실패 로그가 다음 개선 작업의 출발점이다.

## Hit 선별 기준

Vina score는 1차 필터다. score만으로 hit를 확정하지 않는다.

초기 선별 예:

```text
top 50
score <= -9.0 kcal/mol
각 scaffold별 top 3
```

선별 후 반드시 확인할 것:

- pose가 binding site 안에 있는가
- reference ligand와 방향이 말이 되는가
- 핵심 residue interaction이 보존되는가
- clash나 비현실적인 접힘이 없는가
- 같은 scaffold가 너무 많이 중복되지 않는가
- 분자량, logP, reactive group 같은 기본 drug-likeness 문제가 심하지 않은가

## 권장 도구 선택

ligand preparation은 가능하면 Meeko를 우선 사용한다.

```text
RDKit: SMILES parsing, 3D conformer 생성
Meeko: AutoDock/Vina용 ligand PDBQT preparation
Vina: docking
ChimeraX: pose 시각화
```

Open Babel은 빠른 호환성 확인이나 fallback으로 유용하다.
단, backend가 바뀌면 charge, rotatable bond, atom type 처리 차이 때문에 score와 pose가 달라질 수 있다.

## 재현성 체크리스트

run 시작 전에 다음 정보를 기록한다.

```text
run ID
date
server name
script commit 또는 파일 버전
receptor file checksum
config.txt
ligand_list.smi checksum
Vina version
Meeko version
RDKit version
prep backend
random seed
```

실행 예:

```bash
vina --version
python -c "import meeko, rdkit; print(meeko.__version__); print(rdkit.__version__)"
shasum -a 256 receptor/target.pdbqt inputs/config.txt inputs/ligand_list.smi
```

## 흔한 실패와 대응

### receptor/config 오류

증상:

```text
Vina가 receptor를 못 찾음
모든 pose가 이상한 위치에 나옴
score가 비정상적으로 약함
```

대응:

```text
config의 receptor 경로 확인
box center/size를 ChimeraX에서 시각적으로 확인
reference ligand 주변에 box가 놓였는지 확인
```

### ligand preparation 실패

증상:

```text
PDBQT 생성 실패
charge assignment 실패
SMILES parse 실패
```

대응:

```text
문제 ligand만 따로 빼서 재현
salt/mixture SMILES 정리
protonation/tautomer 상태 확인
Meeko와 Open Babel backend 비교
```

### 대규모 실행 중 일부 실패

일부 ligand 실패는 정상적인 상황이다.
전체 run을 멈추기보다 실패를 `summary.csv`에 기록하고 다음 ligand로 넘어가게 한다.

## 서버 운영 팁

1K 이상에서는 다음 원칙을 권장한다.

- 한 프로세스가 모든 ligand를 붙잡지 않게 list를 나눈다.
- part별 출력 폴더를 분리한다.
- `vina.log`를 ligand별로 저장한다.
- 중간 결과를 주기적으로 백업한다.
- 같은 run ID 아래에서 receptor/config를 바꾸지 않는다.
- CPU 수를 서버 상황에 맞게 제한한다.

## 실습 코드에서 가져갈 최소 요소

다른 프로젝트로 옮길 때 꼭 필요한 것은 다음이다.

```text
dock_vina_modern.py
compare_summaries.py
ligand_list.smi 형식
config.txt 형식
runs/run_id/ 출력 규칙
```

그 다음 확장하면 좋은 스크립트:

```text
split_ligands.py
merge_summaries.py
select_hits.py
```

이 세 가지가 추가되면 작은 실습 workflow가 서버용 docking campaign workflow로 자연스럽게 확장된다.
