
import base64
import json
import math
import subprocess
from pathlib import Path

import requests

base_url = "http://127.0.0.1:3000"

# Получаем данные для авторизации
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

# Получаем дашборд из Grafana
response = requests.get(
    base_url + "/api/dashboards/uid/credit-scoring-ml-quality",
    auth=auth,
    timeout=15
)

response.raise_for_status()

body = response.json()
dashboard = body["dashboard"]

assert dashboard["uid"] == "credit-scoring-ml-quality"
assert len(dashboard["panels"]) == 17

print("Дашборд:", dashboard["title"])
print("Количество панелей:", len(dashboard["panels"]))

# Сравниваем запросы с локальным JSON
path = Path(
    "k8s/monitoring/grafana/dashboards/ml-quality.json"
)

local_dashboard = json.loads(path.read_text())

local_queries = {}
actual_queries = {}

for panel in local_dashboard["panels"]:

    for target in panel["targets"]:

        key = (panel["id"], target["refId"])

        local_queries[key] = target["expr"]

for panel in dashboard["panels"]:

    for target in panel["targets"]:

        key = (panel["id"], target["refId"])

        actual_queries[key] = target["expr"]

assert local_queries == actual_queries
assert len(actual_queries) == 18

print("Запросы совпадают с локальным JSON")

# Проверяем запросы через источник данных Grafana
url = (
    base_url
    + "/api/datasources/proxy/uid/prometheus/api/v1/query"
)

scenarios = [
    ".*",
    "normal",
    "data_drift",
    "concept_drift",
    "normal|data_drift",
    "normal|concept_drift",
    "data_drift|concept_drift"
]

checked = 0

for scenario in scenarios:

    print("\nСценарий:", scenario)

    for panel in dashboard["panels"]:

        for target in panel["targets"]:

            query = target["expr"].replace(
                "${scenario:regex}",
                scenario
            )

            assert 'environment="experiment"' in query

            response = requests.get(
                url,
                params={"query": query},
                auth=auth,
                timeout=15
            )

            response.raise_for_status()

            data = response.json()

            assert data["status"] == "success"

            result = data["data"]["result"]

            if panel["id"] in [8, 9] and scenario in [
                "normal",
                "data_drift",
                "normal|data_drift"
            ]:

                assert len(result) == 0

                print(panel["title"], "- Not evaluated")

            else:

                assert len(result) > 0, query

                for item in result:

                    value = float(item["value"][1])

                    assert math.isfinite(value)

                    labels = item["metric"]

                    if "scenario" in labels and scenario != ".*":

                        assert labels["scenario"] in scenario.split("|")

                print(panel["title"], "- OK")

            checked += 1

assert checked == 126

print("\nПанелей:", len(dashboard["panels"]))
print("PromQL-запросов:", len(actual_queries))
print("Вариантов фильтрации:", len(scenarios))
print("Проверено комбинаций:", checked)
print("Все проверки ML-дашборда пройдены")
