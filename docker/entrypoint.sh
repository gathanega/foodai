#!/bin/sh
set -e

cd /var/www/html

# Direktori runtime Laravel.
mkdir -p \
    storage/app/private \
    storage/app/public \
    storage/framework/cache/data \
    storage/framework/sessions \
    storage/framework/views \
    storage/logs \
    bootstrap/cache \
    database \
    /var/lib/foodai

touch /var/lib/foodai/database.sqlite

# APP_KEY: pakai env bila ada, atau buat sekali dan simpan di volume storage.
if [ -z "${APP_KEY:-}" ]; then
    KEY_FILE="storage/app/.appkey"
    if [ -f "$KEY_FILE" ]; then
        APP_KEY="$(cat "$KEY_FILE")"
    else
        APP_KEY="base64:$(php -r 'echo base64_encode(random_bytes(32));')"
        printf '%s' "$APP_KEY" > "$KEY_FILE"
    fi
    export APP_KEY
fi

php artisan migrate --force --no-interaction

# Data contoh hanya diisi bila tabel scans masih kosong.
php artisan db:seed --class=ScanSeeder --force --no-interaction

php artisan config:cache
php artisan route:cache
php artisan view:cache

# Berkas runtime harus bisa ditulis Apache (www-data).
chown -R www-data:www-data storage bootstrap/cache database /var/lib/foodai || true

exec apache2-foreground
