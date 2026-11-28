#!/bin/bash

set -e
set -o pipefail

# Проверяем наличие сетевых политик
for NAMESPACE in credit-scoring-staging credit-scoring; do
    kubectl get networkpolicy \
        default-deny-ingress \
        allow-backend-ingress \
        allow-frontend-ingress \
        -n "$NAMESPACE"
done

# Проверяем работоспособность приложения
bash k8s/ci/smoke-test.sh credit-scoring-staging
bash k8s/ci/smoke-test.sh credit-scoring

# Проверяем сетевую изоляцию
for SOURCE in credit-scoring-staging credit-scoring; do

    if [ "$SOURCE" = "credit-scoring-staging" ]; then
        TARGET="credit-scoring"
    else
        TARGET="credit-scoring-staging"
    fi

    echo "=== Testing: $SOURCE -> $TARGET ==="

    kubectl exec -i \
        -n "$SOURCE" \
        deployment/credit-scoring-backend -- \
        python - "$TARGET" <<'PY'
import sys
import socket
import urllib.request
import urllib.error

namespace = sys.argv[1]

services = [
    ("credit-scoring-backend", 8000, "/health"),
    ("credit-scoring-frontend", 8501, "/_stcore/health")
]

failures = 0

for service, port, path in services:
    host = f"{service}.{namespace}.svc.cluster.local"
    url = f"http://{host}:{port}{path}"

    # Проверяем разрешение DNS
    print("DNS:", socket.gethostbyname(host))
    print("Testing:", url)

    try:
        response = urllib.request.urlopen(url, timeout=5)
        print("FAIL: connection allowed", response.status)
        failures += 1

    except (urllib.error.URLError, TimeoutError) as error:
        reason = getattr(error, "reason", error)

        if isinstance(reason, TimeoutError):
            print("PASS: connection blocked")
        else:
            print("FAIL: unexpected error", error)
            failures += 1

if failures > 0:
    raise SystemExit(1)

print("Isolation tests passed")
PY

done

echo "All network policy tests passed"

# Проверяем доступность и изоляцию метрик
bash k8s/ci/test-metrics.sh
