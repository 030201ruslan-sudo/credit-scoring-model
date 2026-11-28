import base64
import json
import subprocess

import requests

base_url = "http://127.0.0.1:3000"

# Проверяем состояние Grafana
response = requests.get(
    base_url + "/api/health",
    timeout=15
)

response.raise_for_status()

health = response.json()

print("Grafana version:", health["version"])
print("Database:", health["database"])

assert health["database"] == "ok"

print("Grafana health: OK")

# Получаем учетные данные из Kubernetes Secret
secret = subprocess.check_output(
    [
        "kubectl", "get", "secret", "grafana-admin",
        "-n", "monitoring", "-o", "json"
    ],
    text=True
)

data = json.loads(secret)["data"]

username = base64.b64decode(
    data["admin-user"]
).decode()

password = base64.b64decode(
    data["admin-password"]
).decode()

auth = (username, password)

# Проверяем запрет анонимного доступа
response = requests.get(
    base_url + "/api/user",
    timeout=15,
    allow_redirects=False
)

assert response.status_code == 401

print("Anonymous access: Disabled")

# Проверяем авторизацию
response = requests.get(
    base_url + "/api/user",
    auth=auth,
    timeout=15
)

response.raise_for_status()

user = response.json()

assert user["login"] == username
assert user["isGrafanaAdmin"] is True

print("Administrator authentication: OK")

# Проверяем источник данных Prometheus
response = requests.get(
    base_url + "/api/datasources/uid/prometheus",
    auth=auth,
    timeout=15
)

response.raise_for_status()

source = response.json()

print("Data source:", source["name"])
print("Data source type:", source["type"])
print("Data source URL:", source["url"])
print("Default data source:", source["isDefault"])

assert source["type"] == "prometheus"
assert source["isDefault"] is True
assert source["uid"] == "prometheus"

assert source["url"] == (
    "http://prometheus-server.monitoring.svc.cluster.local"
)

print("Data source provisioning: OK")

# Проверяем соединение Grafana с Prometheus
response = requests.get(
    base_url + "/api/datasources/uid/prometheus/health",
    auth=auth,
    timeout=15
)

response.raise_for_status()

source_health = response.json()

print("Data source health:", source_health)

assert source_health["status"] == "OK"

print("Grafana to Prometheus connection: OK")

# Выполняем запросы через Grafana
queries = {
    "Healthy targets": "sum(up)",

    "Backend availability":
        'sum by (environment) (up{job="credit-scoring-backend"})',

    "Node available memory MiB":
        "node_memory_MemAvailable_bytes / 1024 / 1024",

    "Backend replicas":
        'kube_deployment_status_replicas_available{deployment="credit-scoring-backend"}',

    "Model predictions":
        'sum by (environment) (model_predictions_total{job="credit-scoring-backend"})',

    "Model inference errors":
        'sum by (environment) (model_inference_errors_total{job="credit-scoring-backend"})'
}

results = {}

for name, query in queries.items():

    response = requests.get(
        base_url
        + "/api/datasources/proxy/uid/prometheus/api/v1/query",
        params={"query": query},
        auth=auth,
        timeout=15
    )

    response.raise_for_status()

    body = response.json()

    assert body["status"] == "success"

    result = body["data"]["result"]

    assert len(result) > 0, name + ": no data"

    print("\n" + name)

    for item in result:

        labels = item["metric"]
        value = float(item["value"][1])

        print(
            labels.get("environment", ""),
            labels.get("namespace", ""),
            "=",
            round(value, 4)
        )

    results[name] = result

assert float(
    results["Healthy targets"][0]["value"][1]
) == 12

expected_targets = {
    "production": 2,
    "staging": 1
}

assert len(results["Backend availability"]) == 2

for item in results["Backend availability"]:

    environment = item["metric"]["environment"]

    assert float(item["value"][1]) == expected_targets[environment]

for item in results["Model inference errors"]:
    assert float(item["value"][1]) == 0

print("\nGrafana PromQL tests:", len(results), "/", len(queries))
print("All Grafana verification tests passed")
