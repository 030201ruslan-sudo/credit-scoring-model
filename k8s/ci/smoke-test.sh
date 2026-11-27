#!/bin/bash

set -e
set -o pipefail

NAMESPACE=$1

# Получаем имя Backend Pod
POD=$(kubectl get pods \
    -n "$NAMESPACE" \
    -l app=credit-scoring-backend \
    -o jsonpath='{.items[0].metadata.name}')

# Проверяем приложение внутри Kubernetes
kubectl exec -i -n "$NAMESPACE" "$POD" -- python - <<'PY'
import os
import json
import urllib.request
import urllib.error
import time

backend_url = "http://credit-scoring-backend:8000"
frontend_url = "http://credit-scoring-frontend:8501"

# Ждем готовности сервисов
for url in [backend_url + "/health", frontend_url + "/_stcore/health"]:
    for attempt in range(15):
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                assert response.status == 200

            print(url, "OK")
            break

        except (urllib.error.URLError, TimeoutError) as error:
            print("Attempt", attempt + 1, ":", error)

            if attempt == 14:
                raise

            time.sleep(2)

# Проверяем ответ Backend
with urllib.request.urlopen(backend_url + "/health", timeout=10) as response:
    result = json.load(response)
    assert result["status"] == "ok"

print("Backend health: OK")
print("Frontend health: OK")

# Тестовые данные клиента
data = {
    "LIMIT_BAL": 160000,
    "SEX": 1,
    "EDUCATION": 1,
    "MARRIAGE": 1,
    "AGE": 35,
    "PAY_0": 0,
    "PAY_2": 0,
    "PAY_3": 0,
    "PAY_4": 0,
    "PAY_5": 0,
    "PAY_6": 0
}

for i in range(1, 7):
    data[f"BILL_AMT{i}"] = 0
    data[f"PAY_AMT{i}"] = 0

# Получаем прогноз
request = urllib.request.Request(
    backend_url + "/predict",
    data=json.dumps(data).encode(),
    headers={
        "Content-Type": "application/json",
        "X-API-Key": os.environ["API_KEY"]
    },
    method="POST"
)

with urllib.request.urlopen(request, timeout=10) as response:
    result = json.load(response)

probability = result["default_probability"]
prediction = result["default_prediction"]

assert 0 <= probability <= 1
assert prediction in [0, 1]
assert prediction == int(probability >= 0.5)

print("Prediction:", prediction)
print("Probability:", probability)
print("Model prediction: OK")

# Проверяем неправильный API-ключ
request.add_header("X-API-Key", "wrong_key")

try:
    urllib.request.urlopen(request, timeout=10)
except urllib.error.HTTPError as error:
    assert error.code == 401
    print("API authentication: OK")
else:
    raise AssertionError("Invalid API key was accepted")

print("All smoke tests passed")
PY
