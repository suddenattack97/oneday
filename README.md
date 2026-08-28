# 하루의 결

날짜를 고르면 그날의 이름(요일, 공휴일, 절기, 기념일)과 운세, 1080x1350 피드 이미지를 만듭니다.
글은 PNG로 저장하기 전까지 캔버스에서 옮기고 고칠 수 있습니다.

## 한 번만

프로젝트 폴더 /workspace/day-fortune 에서:

    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    npm install

이미 .venv 와 node_modules 가 있으면 생략합니다.

## 실행

    npm start

창이 열리면 날짜, 여러 개(장 수), 만들기를 누르면 됩니다.
피드 글은 무슨 날 / 운세 로 바꾸고, 글을 클릭해 옮기거나 고친 뒤 PNG 저장을 누르면 output 폴더에 1080x1350 PNG가 생깁니다.

백엔드만:

    .venv/bin/python python/backend.py --date 2026-08-28 --count 3

같은 날짜를 다시 넣어도 글과 그림은 매번 다릅니다.
