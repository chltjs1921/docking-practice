# docking_실습4.pdf 현대화 메모

## 대상 자료

- 원본: `material/docking_실습4.pdf`
- 핵심 실습 범위: 6-9쪽
- 주제: 병렬 computing을 이용한 대규모 docking simulation

## 현대화 필요 여부

실행 예시는 현대화가 필요하다.

병렬 처리 개념, 작업 큐, worker, 결과 취합 구조는 여전히 유효하다. 하지만 원본 실행 예시는 `qvina02`와 특정 `mdock_vina.py` 구현에 의존한다. 현재 로컬 macOS 실습에서는 Vina 실행 파일을 인자로 받는 작은 병렬 실습으로 재구성하는 것이 좋다.

## 유지 가능한 내용

- ligand 목록을 여러 작업으로 나누는 개념
- worker process가 queue에서 작업을 가져가는 구조
- 각 작업의 docking 결과와 score를 저장하는 구조
- 여러 컴퓨터/프로세스를 활용한 대규모 docking workflow 개념
- master/worker, todo/current/done 상태 관리 아이디어

## 현대화해야 하는 내용

### 6쪽: 실습 코드 실행

기존:

```bash
python mdock_vina.py -v qvina02 -c config.txt -s ligand_list.smi -d dock -o dock.txt -p 16
```

현대화:

```bash
conda run -n docking python TGFR_m/mdock_vina_modern.py \
  --vina vina \
  --config TGFR_m/config.txt \
  --smi TGFR_m/ligand_list.smi \
  --dock-dir TGFR_m/dock_parallel \
  --out TGFR_m/dock_scores.tsv \
  --workers 4
```

macOS 로컬 실습에서는 `--workers 4` 정도를 기본값으로 둔다. 노트북 실습에서 `16`은 과할 수 있다.

이 repo에는 현대화 실습용 스크립트 `TGFR_m/mdock_vina_modern.py`를 추가했다.
먼저 작은 smoke test로 시작한다.

```bash
conda run -n docking python TGFR_m/mdock_vina_modern.py \
  --config TGFR_m/config.txt \
  --smi TGFR_m/ligand_list.smi \
  --limit 4 \
  --dock-dir TGFR_m/dock_parallel \
  --out TGFR_m/dock_scores.tsv \
  --workers 4
```

검증 결과 예시:

```text
Loaded 4 ligands; running 4 worker(s).
ok     CHEMBL341280   score=-10.851
ok     CHEMBL519948   score=-9.878
ok     CHEMBL480742   score=-10.988
ok     CHEMBL517068   score=-9.889
Wrote TGFR_m/dock_scores.tsv (4/4 succeeded).
```

Vina는 확률적 탐색을 사용하므로 같은 입력이라도 score가 조금 달라질 수 있다.

### 주요 함수 설명

기존 함수 개념은 유지하되, 도구 의존성은 일반화한다.

```text
docking(vina, config_file, ligand_file, output_file)
- 지정한 vina 실행 파일로 docking을 수행한다.

read_score(dock_pdbqt_file)
- Vina 결과 PDBQT의 `REMARK VINA RESULT`에서 best score를 추출한다.

worker(queue, params, result_store)
- ligand 작업을 하나씩 가져와 PDBQT 생성, docking, score 추출을 수행한다.
```

### 7쪽: PVSdock 참고

개념 자료로 유지 가능하다.

다만 실습에서는 여러 컴퓨터/NFS 기반 병렬화를 바로 다루기보다, 한 컴퓨터에서 multiprocessing을 먼저 실습한다.

현대화 설명:

```text
로컬 병렬화: 한 Mac 안에서 여러 프로세스가 ligand를 나눠 처리
분산 병렬화: 여러 컴퓨터가 공유 파일시스템이나 작업 큐를 통해 ligand를 나눠 처리
```

### 9쪽: 작업 진행 과정 예시

workflow 디렉터리 구조 설명은 유지 가능하다.

현대화 시 단순 버전과 확장 버전으로 나눈다.

단순 로컬 실습:

```text
dock_parallel/
├── CHEMBL519948/
│   ├── ligand.pdbqt
│   └── docked.pdbqt
├── CHEMBL480742/
│   ├── ligand.pdbqt
│   └── docked.pdbqt
└── dock_scores.tsv
```

확장 분산 실습:

```text
workflow/
├── todo
├── current
├── done
└── master
```

## 권장 현대화 실습 흐름

```text
1. 먼저 실습3의 단일 프로세스 자동화가 동작하는지 확인
2. 같은 ligand_list.smi를 사용해 worker 수만 늘림
3. 각 ligand 작업 폴더에 결과를 저장
4. 모든 worker 종료 후 score를 하나의 TSV로 취합
5. 상위 score ligand를 ChimeraX에서 시각적으로 검토
```

## 학생에게 강조할 점

- 병렬화는 docking 개념을 바꾸지 않고 처리량을 늘리는 방법이다.
- 병렬화 전에 단일 ligand docking이 안정적으로 동작해야 한다.
- worker 수를 CPU 코어 수보다 지나치게 크게 잡으면 오히려 느려질 수 있다.
- 대규모 docking에서는 실패한 ligand를 기록하고 재시도할 수 있는 구조가 중요하다.
- 최종 결과는 score 표만으로 끝내지 말고 대표 pose를 ChimeraX에서 확인해야 한다.
