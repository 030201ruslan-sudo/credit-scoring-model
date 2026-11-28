#!/bin/bash

set -e

# Находим файл авторизации Google Drive
GDRIVE_CREDENTIALS=$(find "$HOME/Library/Caches/pydrive2fs" -name "default.json" -print -quit)

if [ ! -f "$GDRIVE_CREDENTIALS" ]; then
    echo "Файл авторизации Google Drive не найден"
    exit 1
fi

# Собираем backend с DVC
docker build \
    --secret id=dvc_config,src=.dvc/config.local \
    --secret id=gdrive_credentials,src="$GDRIVE_CREDENTIALS" \
    -t credit-scoring-backend:v6 .

# Собираем frontend
docker build -t credit-scoring-frontend:v4 frontend/

docker images
