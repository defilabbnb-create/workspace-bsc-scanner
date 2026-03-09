#!/bin/bash
set -euo pipefail
cd /Users/v188/workspace-bsc-scanner

ROOT_DIR="${OPENCLAW_FLEET_DEPLOY_ROOT:-$HOME/openclaw-fleet}"
DOMAIN="${OPENCLAW_FLEET_DOMAIN:-fleet.local}"
API_HOST="${OPENCLAW_FLEET_HOST:-127.0.0.1}"
API_PORT="${OPENCLAW_FLEET_PORT:-8765}"
CONSOLE_PORT="${OPENCLAW_FLEET_STREAMLIT_PORT:-8510}"
REFRESH="${OPENCLAW_FLEET_REFRESH:-20}"
SERVER="${OPENCLAW_FLEET_SERVER:-auto}"

mkdir -p "$ROOT_DIR/bin" "$ROOT_DIR/logs" "$ROOT_DIR/nginx"

cat > "$ROOT_DIR/bin/run_fleet_api.sh" <<EOF
#!/bin/bash
set -euo pipefail
cd /Users/v188/workspace-bsc-scanner
export OPENCLAW_FLEET_HOST="$API_HOST"
export OPENCLAW_FLEET_PORT="$API_PORT"
export OPENCLAW_FLEET_SERVER="$SERVER"
exec bash scripts/run_openclaw_fleet_api.sh
EOF
chmod +x "$ROOT_DIR/bin/run_fleet_api.sh"

cat > "$ROOT_DIR/bin/run_fleet_console.sh" <<EOF
#!/bin/bash
set -euo pipefail
cd /Users/v188/workspace-bsc-scanner
export OPENCLAW_FLEET_API="http://$API_HOST:$API_PORT"
export OPENCLAW_FLEET_STREAMLIT_PORT="$CONSOLE_PORT"
export OPENCLAW_FLEET_REFRESH="$REFRESH"
exec bash scripts/run_openclaw_fleet_console.sh
EOF
chmod +x "$ROOT_DIR/bin/run_fleet_console.sh"

cat > "$ROOT_DIR/nginx/openclaw-fleet.nginx.conf" <<EOF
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

cat > "$ROOT_DIR/README.txt" <<EOF
OpenClaw Fleet remote bootstrap generated.

API:
  $ROOT_DIR/bin/run_fleet_api.sh

Console:
  $ROOT_DIR/bin/run_fleet_console.sh

Nginx example:
  $ROOT_DIR/nginx/openclaw-fleet.nginx.conf

Logs directory:
  $ROOT_DIR/logs
EOF

echo "REMOTE_BOOTSTRAP_READY root=$ROOT_DIR api=$API_HOST:$API_PORT console=$CONSOLE_PORT domain=$DOMAIN"
