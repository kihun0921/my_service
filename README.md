# 우리 지역 체크인 📍

지역을 방문한 기록(이름·지역·만족도·메모)을 남기고 저장할 수 있는 서비스입니다.
FastAPI 백엔드가 기록을 파일(JSONL)에 저장하고, Streamlit 프런트엔드에서 입력·조회·통계·검색·CSV 내보내기를 할 수 있습니다.
누가 어느 지역에 얼마나 만족했는지 한눈에 확인하고, 필요하면 조건에 맞는 기록만 걸러 엑셀로 내려받을 수 있습니다.

## 기능 목록

1. **방문 기록 입력 폼** — 이름·지역·만족도·메모 입력
2. **기록 저장 API** — 입력한 기록을 `backend/data/records.jsonl`에 한 줄씩 저장
3. **폼과 저장 API 연동** — 폼 제출 시 실제로 파일에 저장되고, 새로고침해도 유지
4. **사용자 이름별 조회** — 이름으로 내가 남긴 기록만 조회, 평균 만족도 확인
5. **지역별 통계 대시보드** — 총 기록 수·참여자 수·전체 평균 만족도, 지역별 평균 만족도 그래프
6. **기록 삭제** — id로 잘못 남긴 기록 삭제 (표·통계에 즉시 반영)
7. **검색·필터** — 지역·최소 만족도·메모 키워드로 기록 필터링 (사이드바, AND 조건)
8. **CSV 내보내기** — 필터가 적용된 기록을 한글이 깨지지 않는 CSV로 다운로드
9. **탭 기반 화면 구성** — "기록 남기기 / 내 기록 / 전체 현황" 3개 탭으로 화면 정리

## 프로젝트 구조

```
backend/    FastAPI 서버 (main.py, requirements.txt)
frontend/   Streamlit 화면 (app.py, requirements.txt)
```

## 로컬에서 실행하는 방법

### 1. conda 환경 만들기

```bash
conda create -n my_service python=3.11 -y
conda activate my_service
```

### 2. 패키지 설치

```bash
pip install -r backend/requirements.txt
pip install -r frontend/requirements.txt
```

### 3. 백엔드 실행 (터미널 1)

```bash
cd backend
uvicorn main:app --reload
```

- API 문서: http://localhost:8000/docs
- 기록은 `backend/data/records.jsonl` 파일에 저장됩니다 (`.gitignore`에 포함되어 있어 깃에는 올라가지 않습니다).

### 4. 프런트엔드 실행 (터미널 2)

```bash
cd frontend
streamlit run app.py
```

- 화면 접속: http://localhost:8501
- 백엔드 주소를 바꾸고 싶다면 `BACKEND_URL` 환경변수를 지정하세요 (기본값: `http://localhost:8000`).

두 터미널 모두 켜져 있어야 정상 동작합니다. 백엔드가 꺼져 있으면 프런트엔드에서 "백엔드 서버(8000번)에 연결할 수 없습니다" 안내가 표시됩니다.
