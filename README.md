# BirthLotto WebApp

생년월일 기반 재미용 로또 번호 추천 웹앱입니다. Flask 백엔드와 단일 페이지 프론트엔드로 구성되어 있으며, 동행복권 회차별 JSON 응답을 활용해 최신 회차 요약과 번호 추천 API를 제공합니다.

## 주요 기능
- 생년월일 기반 번호 5세트 추천
- 추천 스타일: 균형형, 생일반영형, 최근회차회피형, 랜덤강화형
- 고정번호 / 제외번호 입력
- 최신 회차 및 최근 회차 데이터 요약
- `/api/summary`, `/api/recommend`, `/health` API 제공

## 로컬 실행
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

브라우저에서 `http://localhost:5000` 접속

## Render 배포
Render는 Flask 서비스에 대해 Python 3 환경, `pip install -r requirements.txt` 빌드 명령, `gunicorn app:app` 또는 동등한 Gunicorn 시작 명령을 사용해 배포할 수 있습니다.

이 프로젝트는 `render.yaml`과 `gunicorn.conf.py`를 포함하고 있어 바로 연결 배포가 가능합니다.

### Render 설정 예시
- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn -c gunicorn.conf.py app:app`

## 구조
```text
birthlotto-webapp/
├── app.py
├── gunicorn.conf.py
├── render.yaml
├── requirements.txt
├── README.md
├── templates/
│   └── index.html
└── static/
    ├── app.js
    └── style.css
```

## 주의
이 서비스는 재미용 추천 서비스이며, 실제 당첨을 보장하지 않습니다.
