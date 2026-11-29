
#!/usr/bin/env bash

set -e
set -o pipefail

# Переходим в корень проекта
cd "$(dirname "$0")/../.."

MONITORING="k8s/monitoring"

echo "=== Проверяем окружение ==="

test "$(kubectl config current-context)" = "minikube"

kubectl get namespace credit-scoring
kubectl get namespace credit-scoring-staging

kubectl get storageclass standard

echo "=== Подключаем репозитории Helm ==="

helm repo add prometheus-community \
    https://prometheus-community.github.io/helm-charts \
    --force-update

helm repo add grafana-community \
    https://grafana-community.github.io/helm-charts \
    --force-update

helm repo add grafana \
    https://grafana.github.io/helm-charts \
    --force-update

helm repo update

echo "=== Создаем пространство имен ==="

kubectl apply -f "$MONITORING/namespace.yaml"

echo "=== Устанавливаем ML Monitoring Exporter ==="

bash "$MONITORING/ml-exporter/install.sh"

echo "=== Устанавливаем Prometheus ==="

helm upgrade --install prometheus \
    prometheus-community/prometheus \
    --namespace monitoring \
    --version "$(cat "$MONITORING/prometheus/chart-version.txt")" \
    -f "$MONITORING/prometheus/values.yaml" \
    --wait \
    --timeout 600s

echo "=== Устанавливаем Loki ==="

helm upgrade --install loki \
    grafana-community/loki \
    --namespace monitoring \
    --version "$(cat "$MONITORING/loki/chart-version.txt")" \
    -f "$MONITORING/loki/values.yaml" \
    --wait \
    --timeout 600s

echo "=== Настраиваем сетевой доступ к Loki ==="

kubectl apply -f "$MONITORING/loki/network-policy.yaml"

echo "=== Настраиваем права доступа Alloy ==="

kubectl apply -f "$MONITORING/alloy/rbac.yaml"

echo "=== Устанавливаем Alloy ==="

helm upgrade --install alloy \
    grafana/alloy \
    --namespace monitoring \
    --version "$(cat "$MONITORING/alloy/chart-version.txt")" \
    -f "$MONITORING/alloy/values.yaml" \
    --wait \
    --timeout 600s

echo "=== Проверяем Secret Grafana ==="

# Создаем пароль только при отсутствии Secret
if kubectl get secret grafana-admin \
    -n monitoring >/dev/null 2>&1; then

    echo "Используем существующий Secret"

else

    python - <<'PY'
import json
import secrets
import subprocess

secret = {
    "apiVersion": "v1",
    "kind": "Secret",
    "metadata": {
        "name": "grafana-admin",
        "namespace": "monitoring"
    },
    "type": "Opaque",
    "stringData": {
        "admin-user": "admin",
        "admin-password": secrets.token_urlsafe(32)
    }
}

subprocess.run(
    ["kubectl", "create", "-f", "-"],
    input=json.dumps(secret),
    text=True,
    check=True
)
PY

    echo "Secret Grafana создан"

fi

echo "=== Подключаем дашборды Grafana ==="

for DASHBOARD in application infrastructure logs ml-quality; do

    kubectl create configmap "grafana-$DASHBOARD-dashboard" \
        -n monitoring \
        --from-file="$DASHBOARD.json=$MONITORING/grafana/dashboards/$DASHBOARD.json" \
        --dry-run=client -o yaml | kubectl apply -f -

done

echo "=== Устанавливаем Grafana и правила алертов ==="

helm upgrade --install grafana \
    grafana-community/grafana \
    --namespace monitoring \
    --version "$(cat "$MONITORING/grafana/chart-version.txt")" \
    -f "$MONITORING/grafana/values.yaml" \
    -f "$MONITORING/grafana/alerting.yaml" \
    --wait \
    --timeout 600s

echo "=== Проверяем готовность компонентов ==="

for COMPONENT in prometheus-server prometheus-kube-state-metrics alloy grafana; do

    kubectl rollout status "deployment/$COMPONENT" \
        -n monitoring --timeout=180s

done

kubectl rollout status \
    daemonset/prometheus-prometheus-node-exporter \
    -n monitoring --timeout=180s

kubectl rollout status statefulset/loki \
    -n monitoring --timeout=180s

echo "=== Проверяем состояние мониторинга ==="

helm list -n monitoring

kubectl get pods -n monitoring

kubectl get pvc -n monitoring

kubectl get networkpolicy -n monitoring

echo "Развертывание системы мониторинга завершено"
