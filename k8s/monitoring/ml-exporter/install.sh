
#!/usr/bin/env bash

set -e
set -o pipefail

# Переходим в корень проекта
cd "$(dirname "$0")/../../.."

REPORTS="data/monitoring/reports"
EXPORTER="k8s/monitoring/ml-exporter"

echo "=== Проверяем окружение ==="

test "$(kubectl config current-context)" = "minikube"

kubectl get namespace monitoring

echo "=== Проверяем наличие отчетов ==="

for FILE in \
    data_drift_summary.csv \
    prediction_drift_summary.csv \
    concept_drift_summary.csv \
    model_performance_summary.csv
do

    test -s "$REPORTS/$FILE"

    echo "$FILE - OK"

done

echo "=== Определяем время расчета отчетов ==="

RUN_TIMESTAMP=$(python - <<'PY'
from pathlib import Path

folder = Path("data/monitoring/reports")

files = [
    "data_drift_summary.csv",
    "prediction_drift_summary.csv",
    "concept_drift_summary.csv",
    "model_performance_summary.csv"
]

print(min(
    (folder / name).stat().st_mtime
    for name in files
))
PY
)

echo "Время расчета: $RUN_TIMESTAMP"

echo "=== Собираем Docker-образ exporter ==="

docker build \
    -f Dockerfile.monitoring \
    -t ml-monitoring-exporter:v2 \
    .

echo "=== Загружаем образ в Minikube ==="

minikube image load ml-monitoring-exporter:v2 \
    </dev/null

echo "=== Обновляем ConfigMap ==="

kubectl create configmap ml-monitoring-reports \
    -n monitoring \
    --from-file="$REPORTS/data_drift_summary.csv" \
    --from-file="$REPORTS/prediction_drift_summary.csv" \
    --from-file="$REPORTS/concept_drift_summary.csv" \
    --from-file="$REPORTS/model_performance_summary.csv" \
    --from-literal="run_timestamp=$RUN_TIMESTAMP" \
    --dry-run=client -o yaml | kubectl apply -f -

echo "=== Развертываем ML Monitoring Exporter ==="

kubectl apply -f "$EXPORTER/deployment.yaml"

# Перезапускаем exporter для загрузки новых отчетов
kubectl rollout restart \
    deployment/ml-monitoring-exporter \
    -n monitoring

kubectl rollout status \
    deployment/ml-monitoring-exporter \
    -n monitoring --timeout=180s

echo "=== Проверяем состояние exporter ==="

kubectl get pods \
    -n monitoring \
    -l app=ml-monitoring-exporter

kubectl logs \
    deployment/ml-monitoring-exporter \
    -n monitoring

echo "Установка ML Monitoring Exporter завершена"
