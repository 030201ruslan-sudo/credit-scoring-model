#!/bin/bash

set -e
set -o pipefail

NAME=$1
USERS=$2
DURATION=${3:-180}

NAMESPACE=credit-scoring-staging
REPORT="reports/loadtest/$NAME"

mkdir -p "$REPORT"

# Получаем API-ключ
export API_KEY="$(kubectl get secret credit-scoring-secret \
    -n "$NAMESPACE" \
    -o jsonpath='{.data.API_KEY}' | base64 -D)"

if [ -z "$API_KEY" ]
then
    echo "API key not found"
    exit 1
fi

# Записываем конфигурацию приложения
kubectl get deployment credit-scoring-backend \
    -n "$NAMESPACE" -o yaml > "$REPORT/deployment.yaml"

kubectl get pods -n "$NAMESPACE" > "$REPORT/pods_before.txt"

# Собираем метрики ресурсов
(
    while true
    do
        date -u
        kubectl top pods -n "$NAMESPACE"
        kubectl top nodes
        echo "----------------------------------------"
        sleep 15
    done
) > "$REPORT/resources.log" 2>&1 &

METRICS_PID=$!

# Останавливаем сбор метрик при завершении
trap 'kill "$METRICS_PID" 2>/dev/null || true; unset API_KEY' EXIT

# Запускаем нагрузочный тест
set +e
NO_PROXY=127.0.0.1,localhost \
.venv-loadtest/bin/locust \
    -f benchmarks/locustfile.py \
    --host http://127.0.0.1:8080 \
    --headless \
    --users "$USERS" \
    --spawn-rate 5 \
    --run-time "${DURATION}s" \
    --stop-timeout 10 \
    --csv "$REPORT/results" \
    --csv-full-history \
    --html "$REPORT/report.html" \
    2>&1 | tee "$REPORT/locust.log"

EXIT_CODE=$?
set -e
echo "$EXIT_CODE" > "$REPORT/exit_code.txt"
echo "Locust exit code: $EXIT_CODE"

# Проверяем состояние контейнеров после теста
kubectl get pods -n "$NAMESPACE" > "$REPORT/pods_after.txt"

echo "Reports saved to $REPORT"
