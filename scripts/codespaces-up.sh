#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Membuat .env dari .env.example."
fi

if [ -n "${CODESPACE_NAME:-}" ]; then
  domain="${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}"
  codespace="$(printf '%s' "$CODESPACE_NAME" | tr '[:upper:]' '[:lower:]')"
  url="https://${codespace}-8080.${domain}"

  if grep -q '^FOODAI_APP_URL=' .env; then
    sed -i "s|^FOODAI_APP_URL=.*|FOODAI_APP_URL=${url}|" .env
  else
    printf '\nFOODAI_APP_URL=%s\n' "$url" >> .env
  fi

  echo "URL publik Codespaces: ${url}"
fi

docker compose up --build -d

echo "Menunggu Laravel siap di http://127.0.0.1:8080 ..."

ready=0
for _ in $(seq 1 90); do
  if curl -fsS http://127.0.0.1:8080/up >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 2
done

if [ "$ready" -ne 1 ]; then
  echo "Aplikasi belum siap. Log terakhir:"
  docker compose logs --tail=100 app ai
  exit 1
fi

echo "Laravel siap: http://127.0.0.1:8080"
docker compose ps

if [ -n "${CODESPACE_NAME:-}" ]; then
  cat <<'EOF'

Buka tab PORTS di VS Code, pilih port 8080,
lalu ubah Port Visibility menjadi Public dan klik Open in Browser.
EOF
fi
