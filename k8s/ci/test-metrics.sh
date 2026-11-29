#!/bin/bash

set -e
set -o pipefail

# Проверяем метрики в обоих окружениях
for NAMESPACE in credit-scoring-staging credit-scoring; do

    echo "=== Metrics tests: $NAMESPACE ==="

    PODS=$(kubectl get pods \
        -n "$NAMESPACE" \
        -l app=credit-scoring-backend \
        -o jsonpath='{.items[*].metadata.name}')

    test -n "$PODS"

    for POD in $PODS; do

        echo "Testing: $POD"

        kubectl exec \
            -n "$NAMESPACE" \
            "$POD" \
            -- python -c '
from urllib.request import urlopen
from urllib.error import HTTPError

# Проверяем работу API
with urlopen(
    "http://127.0.0.1:8000/health",
    timeout=5
) as response:
    assert response.status == 200

# Проверяем экспорт метрик
with urlopen(
    "http://127.0.0.1:8001/metrics",
    timeout=5
) as response:

    assert response.status == 200
    metrics = response.read().decode()

names = [
    "http_requests_total",
    "http_request_duration_seconds_count",
    "http_requests_in_progress",
    "model_predictions_total",
    "model_inference_duration_seconds_count",
    "model_inference_errors_total",
    "ab_requests_total",
    "ab_predictions_total",
    "ab_inference_duration_seconds_count",
    "ab_inference_errors_total"
]

for name in names:

    assert name in metrics

    print(name + ": OK")

# Проверяем разделение API и метрик
try:
    urlopen(
        "http://127.0.0.1:8000/metrics",
        timeout=5
    )

except HTTPError as error:
    assert error.code == 404

else:
    raise RuntimeError("Metrics exposed on API port")

print("Separate metrics port: OK")
'

        POD_IP=$(kubectl get pod "$POD" \
            -n "$NAMESPACE" \
            -o jsonpath='{.status.podIP}')

        # Frontend должен иметь доступ только к API
        kubectl exec \
            -n "$NAMESPACE" \
            deployment/credit-scoring-frontend \
            -- python -c '
import socket
import sys

host = sys.argv[1]

with socket.create_connection(
    (host, 8000),
    timeout=5
):
    print("API port: accessible")

try:
    connection = socket.create_connection(
        (host, 8001),
        timeout=5
    )

except TimeoutError:
    print("Metrics port: blocked")

else:
    connection.close()
    raise RuntimeError("Metrics network isolation failed")
' "$POD_IP"

    done

    echo "$NAMESPACE metrics tests passed"

done

echo "All Kubernetes metrics tests passed"
