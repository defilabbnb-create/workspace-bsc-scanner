#!/bin/bash
set -euo pipefail
cd /Users/v188/workspace-bsc-scanner

DOMAIN="${OPENCLAW_FLEET_DOMAIN:-fleet.local}"
NGINX_FILE="${OPENCLAW_FLEET_NGINX_FILE:-/tmp/openclaw-fleet.nginx.conf}"
API_HOST="${OPENCLAW_FLEET_HOST:-127.0.0.1}"
API_PORT="${OPENCLAW_FLEET_PORT:-8765}"
CONSOLE_PORT="${OPENCLAW_FLEET_STREAMLIT_PORT:-8510}"

cat > "$NGINX_FILE" <<EOF
server {
    listen 80;
    server_name $DOMAIN;

    location /api/ {
        proxy_pass http://$API_HOST:$API_PORT;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    location / {
        proxy_pass http://127.0.0.1:$CONSOLE_PORT;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
EOF

echo "NGINX_CONFIG_READY $NGINX_FILE domain=$DOMAIN"
