
import json
import subprocess
import time

import requests

URL = "http://127.0.0.1:3100/loki/api/v1"

end = time.time_ns()
start = end - 24 * 60 * 60 * 10**9

# Проверяем прикладные события frontend
events = [
    "Frontend application initialized",
    "Prediction request started",
    "Prediction request completed"
]

for environment in ["production", "staging"]:

    query = (
        '{job="credit-scoring",'
        f'environment="{environment}",'
        'container="frontend"}'
    )

    response = requests.get(
        URL + "/query_range",
        params={
            "query": query,
            "start": str(start),
            "end": str(end),
            "limit": 1000
        },
        timeout=30
    )

    response.raise_for_status()

    messages = []

    for stream in response.json()["data"]["result"]:
        for timestamp, message in stream["values"]:
            messages.append(message)

    print(f"\nОкружение: {environment}")

    for event in events:
        count = sum(event in message for message in messages)

        print(f"{event}: {count}")

        assert count > 0, f"Событие не найдено: {event}"


# Получаем источники логов из Loki
response = requests.get(
    URL + "/series",
    params={
        "match[]": '{job="credit-scoring"}',
        "start": str(start),
        "end": str(end)
    },
    timeout=30
)

response.raise_for_status()

actual = set()

for stream in response.json()["data"]:
    actual.add((
        stream.get("namespace"),
        stream.get("pod"),
        stream.get("container")
    ))


# Получаем работающие контейнеры Kubernetes
expected = set()

for namespace in ["credit-scoring", "credit-scoring-staging"]:

    output = subprocess.check_output(
        ["kubectl", "get", "pods", "-n", namespace, "-o", "json"],
        text=True
    )

    for pod in json.loads(output)["items"]:

        if pod["status"]["phase"] != "Running":
            continue

        for container in pod["spec"]["containers"]:

            if container["name"] in ["backend", "frontend"]:
                expected.add((
                    namespace,
                    pod["metadata"]["name"],
                    container["name"]
                ))


# Сравниваем источники логов
print("\nИсточники логирования:")

for source in sorted(expected):

    status = "OK" if source in actual else "Нет логов"

    print(*source, status)

print("\nОжидается источников:", len(expected))
print("Подтверждено источников:", len(expected & actual))

assert expected
assert expected <= actual, "Не все источники логов найдены"


# Проверяем фильтрацию успешных health probes
response = requests.get(
    URL + "/query_range",
    params={
        "query": (
            '{job="credit-scoring"} '
            '|~ "GET /health HTTP/1[.]1.*200 OK"'
        ),
        "start": str(end - 600 * 10**9),
        "end": str(end),
        "limit": 100
    },
    timeout=30
)

response.raise_for_status()

count = sum(
    len(stream["values"])
    for stream in response.json()["data"]["result"]
)

print("\nЗаписей успешных health probes:", count)

assert count == 0

print("Фильтрация health probes работает")
print("Все проверки логирования пройдены")
