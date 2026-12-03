#!/usr/bin/env bash
# 대학 설문조사 자동화 프로그램 — Linux 서버 설치 (Ubuntu·Rocky 등, systemd)
#   sudo bash install.sh            # 기본: /opt/univ-survey, 포트 8080
#   sudo INSTALL_DIR=/srv/survey PORT=8080 bash install.sh
set -euo pipefail
PKG="$(cd "$(dirname "$0")" && pwd)"
INSTALL_DIR="${INSTALL_DIR:-/opt/univ-survey}"
PORT="${PORT:-8080}"
SVC_USER="univsurvey"
say(){ echo -e "\033[36m▶ $*\033[0m"; }

[ "$(id -u)" -eq 0 ] || { echo "sudo 로 실행해 주세요."; exit 1; }
command -v python3 >/dev/null || { echo "python3 가 필요합니다 (예: sudo apt install python3 python3-venv)"; exit 1; }
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' || { echo "Python 3.10 이상이 필요합니다."; exit 1; }

VER="$(sed -n 's/^VERSION *= *"\(.*\)"/\1/p' "$PKG/app/version.py")"
say "설치 버전: $VER → $INSTALL_DIR"

id "$SVC_USER" >/dev/null 2>&1 || useradd --system --home "$INSTALL_DIR" --shell /usr/sbin/nologin "$SVC_USER"
mkdir -p "$INSTALL_DIR/versions/$VER" "$INSTALL_DIR/data"
cp "$PKG/launcher.py" "$PKG/requirements.txt" "$INSTALL_DIR/"
cp -r "$PKG/app" "$INSTALL_DIR/versions/$VER/"

say "실행 환경 만들기"
[ -x "$INSTALL_DIR/runtime/bin/python" ] || python3 -m venv "$INSTALL_DIR/runtime"
if [ -d "$PKG/wheels" ]; then
  "$INSTALL_DIR/runtime/bin/pip" install -q --no-index --find-links "$PKG/wheels" -r "$PKG/requirements.txt"
else
  "$INSTALL_DIR/runtime/bin/pip" install -q -r "$PKG/requirements.txt"
fi

[ -f "$INSTALL_DIR/state.json" ] || echo "{\"current\": \"$VER\", \"previous\": null, \"pending\": null}" > "$INSTALL_DIR/state.json"
[ -f "$INSTALL_DIR/data/config.json" ] || echo "{\"host\": \"0.0.0.0\", \"port\": $PORT}" > "$INSTALL_DIR/data/config.json"
chown -R "$SVC_USER:$SVC_USER" "$INSTALL_DIR"

say "서비스 등록 (univ-survey)"
cat > /etc/systemd/system/univ-survey.service <<EOF
[Unit]
Description=University Survey Automation
After=network.target

[Service]
User=$SVC_USER
WorkingDirectory=$INSTALL_DIR
ExecStart=$INSTALL_DIR/runtime/bin/python $INSTALL_DIR/launcher.py
Restart=always
RestartSec=5
Environment=PYTHONIOENCODING=utf-8

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now univ-survey
sleep 5
curl -fsS "http://127.0.0.1:$PORT/healthz" && echo
echo -e "\033[32m설치 완료. 브라우저에서 http://<서버주소>:$PORT/admin 에 접속해 최초 설정을 하세요.\033[0m"
