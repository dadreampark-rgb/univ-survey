"""프로그램 실행 진입점: python -m app.server --port 8080"""
import argparse

from waitress import serve

from . import create_app


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--data", default=None, help="데이터 폴더 (기본: 환경변수 SURVEY_DATA 또는 ./data)")
    a = ap.parse_args()
    app = create_app(a.data)
    print(f"설문 프로그램 v{app.config['VERSION']} 시작: http://{a.host}:{a.port}/admin  (데이터: {app.config['DATA_DIR']})", flush=True)
    serve(app, host=a.host, port=a.port, threads=8, url_scheme="http", ident="univ-survey")


if __name__ == "__main__":
    main()
