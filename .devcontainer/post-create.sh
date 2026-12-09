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

  echo "FOODAI_APP_URL=${url}"
fi

cat <<'EOF'

food.ai siap dijalankan. Langkah berikutnya:

  bash scripts/codespaces-up.sh

Setelah aplikasi hidup, buka tab Ports, klik port 8080,
lalu pilih Port Visibility -> Public.
EOF
