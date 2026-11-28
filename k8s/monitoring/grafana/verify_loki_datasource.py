
import base64
import json
import subprocess
import time

import requests

URL = "http://127.0.0.1:3000"

# Получаем данные для авторизации
output = subprocess.check_output(
    [
        "kubectl", "get", "secret", "grafana-admin",
        "-n", "monitoring", "-o", "json"
    ],
    text=True
)

secret = json.loads(output)["data"]

username = base64.b64decode(secret["admin-user"]).decode()
password = base64.b64decode(secret["admin-password"]).decode()

auth = (username, password)

# Проверяем источники данных
response = requests.get(
    URL + "/api/datasources",
    auth=auth,
    timeout=30
)

response.raise_for_status()

datasources = response.json()

print("Источники данных:")

for source in datasources:
    print(source["name"], source["type"], source["url"])

uids = [source["uid"] for source in datasources]

assert "prometheus" in uids
assert "loki" in uids

# Проверяем подключение Loki
response = requests.get(
    URL + "/api/datasources/uid/loki/health",
    auth=auth,
    timeout=30
)

response.raise_for_status()

health = response.json()

print("\nСостояние Loki:", health["status"])

assert health["status"] == "OK"

# Получаем логи через Grafana
end = time.time_ns()
start = end - 24 * 60 * 60 * 10**9

for environment in ["production", "staging"]:

    for container in ["backend", "frontend"]:

        query = (
            '{job="credit-scoring",'
            f'environment="{environment}",'
            f'container="{container}"}}'
        )

        response = requests.get(
            URL + "/api/datasources/proxy/uid/loki/loki/api/v1/query_range",
            auth=auth,
            params={
                "query": query,
                "start": str(start),
                "end": str(end),
                "limit": 100
            },
            timeout=30
        )

        response.raise_for_status()

        result = response.json()["data"]["result"]

        count = sum(
            len(stream["values"])
            for stream in result
        )

        print(f"{environment} / {container}: {count} записей")

        assert count > 0

# Проверяем существующие дашборды
dashboards = [
    "credit-scoring-application",
    "credit-scoring-infrastructure",
    "credit-scoring-logs"
]

print("\nДашборды:")

for uid in dashboards:

    response = requests.get(
        URL + "/api/dashboards/uid/" + uid,
        auth=auth,
        timeout=30
    )

    response.raise_for_status()

    dashboard = response.json()["dashboard"]

    print(dashboard["title"])
    print("Количество панелей:", len(dashboard["panels"]))

    assert len(dashboard["panels"]) > 0

print("\nВсе проверки интеграции Loki и Grafana пройдены")
