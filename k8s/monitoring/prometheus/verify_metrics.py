import math

import requests

base_url = "http://127.0.0.1:9090"

# Проверяем доступность источников метрик
response = requests.get(
    base_url + "/api/v1/targets",
    timeout=15
)

response.raise_for_status()

targets = response.json()["data"]["activeTargets"]

healthy = 0

for target in targets:

    print(
        target["labels"]["job"],
        target["scrapeUrl"],
        target["health"]
    )

    if target["health"] == "up":
        healthy += 1

print("\nHealthy targets:", healthy, "/", len(targets))

# Проверяем метрики инфраструктуры и приложения
queries = {
    "Node CPU usage percent":
        '100 * (1 - avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[1m])))',

    "Node available memory MiB":
        'node_memory_MemAvailable_bytes / 1024 / 1024',

    "Node memory usage percent":
        '100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)',

    "Node filesystem available GiB":
        'node_filesystem_avail_bytes{mountpoint="/var",fstype="ext4"} / 1024 / 1024 / 1024',

    "Backend container CPU millicores":
        '1000 * sum by (namespace, pod) (rate(container_cpu_usage_seconds_total{namespace=~"credit-scoring|credit-scoring-staging",pod=~"credit-scoring-backend-.*",container!="",container!="POD"}[1m]))',

    "Backend container memory MiB":
        'sum by (namespace, pod) (container_memory_working_set_bytes{namespace=~"credit-scoring|credit-scoring-staging",pod=~"credit-scoring-backend-.*",container!="",container!="POD"}) / 1024 / 1024',

    "Running application pods":
        'sum by (namespace) (kube_pod_status_phase{namespace=~"credit-scoring|credit-scoring-staging",phase="Running"})',

    "Available backend replicas":
        'kube_deployment_status_replicas_available{namespace=~"credit-scoring|credit-scoring-staging",deployment="credit-scoring-backend"}',

    "Application container restarts":
        'sum by (namespace) (kube_pod_container_status_restarts_total{namespace=~"credit-scoring|credit-scoring-staging"})',

    "Available backend scrape targets":
        'sum by (environment) (up{job="credit-scoring-backend"})',

    "Model inference errors":
        'sum by (environment) (model_inference_errors_total{job="credit-scoring-backend"})',

    "Kubernetes API requests":
        'sum(rate(apiserver_request_total[1m]))'
}

results = {}
failed = []

for name, query in queries.items():

    print("\n=== " + name + " ===")

    response = requests.get(
        base_url + "/api/v1/query",
        params={"query": query},
        timeout=15
    )

    response.raise_for_status()

    body = response.json()

    result = body["data"]["result"]

    if not result:

        print("FAIL: no data")
        failed.append(name)

        continue

    valid = True

    for item in result:

        value = float(item["value"][1])

        if not math.isfinite(value):
            valid = False

        labels = item["metric"]

        print(
            labels.get("namespace", ""),
            labels.get("pod", ""),
            labels.get("environment", ""),
            labels.get("mountpoint", ""),
            labels.get("instance", ""),
            "=",
            round(value, 4)
        )

    if valid:

        results[name] = result
        print("PASS")

    else:

        failed.append(name)
        print("FAIL: invalid value")

print("\n=== PromQL test summary ===")

print("Passed:", len(results))
print("Failed:", len(failed))
print("Total:", len(queries))

for name in failed:
    print("Failed query:", name)

assert len(targets) > 0
assert healthy == len(targets)
assert len(failed) == 0

# Проверяем количество доступных реплик
expected_replicas = {
    "credit-scoring": 2,
    "credit-scoring-staging": 1
}

replicas = results["Available backend replicas"]

assert len(replicas) == 2

for item in replicas:

    namespace = item["metric"]["namespace"]
    value = float(item["value"][1])

    assert value == expected_replicas[namespace]

# Проверяем количество работающих Pod
expected_pods = {
    "credit-scoring": 3,
    "credit-scoring-staging": 2
}

pods = results["Running application pods"]

assert len(pods) == 2

for item in pods:

    namespace = item["metric"]["namespace"]
    value = float(item["value"][1])

    assert value == expected_pods[namespace]

# Проверяем метрики всех Backend Pod
assert len(results["Backend container CPU millicores"]) == 3

assert len(results["Backend container memory MiB"]) == 3

assert len(results["Node filesystem available GiB"]) == 1

assert float(
    results["Node filesystem available GiB"][0]["value"][1]
) > 0

expected_targets = {
    "production": 2,
    "staging": 1
}

backend_targets = results["Available backend scrape targets"]

assert len(backend_targets) == 2

for item in backend_targets:

    environment = item["metric"]["environment"]

    assert float(item["value"][1]) == expected_targets[environment]

# Проверяем отсутствие ошибок и перезапусков
for item in results["Application container restarts"]:
    assert float(item["value"][1]) == 0

for item in results["Model inference errors"]:
    assert float(item["value"][1]) == 0

print("\nBackend replicas: OK")
print("Running application pods: OK")
print("Container resource metrics: OK")
print("Filesystem metrics: OK")
print("Backend scrape targets: OK")
print("Application restarts: 0")
print("Model inference errors: 0")
print("All infrastructure metrics tests passed")
