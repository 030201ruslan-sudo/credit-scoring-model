import json
import sys
import time
from pathlib import Path

import requests

base_url = "http://127.0.0.1:3100"

test_file = Path("/tmp/loki-verification.json")

# Проверяем доступность Loki
response = requests.get(
    base_url + "/ready",
    timeout=15
)

response.raise_for_status()

print("Loki readiness: OK")

if "--read-only" not in sys.argv:

    # Создаем искусственные тестовые логи
    timestamp = time.time_ns()

    test_id = str(timestamp)

    messages = [
        "INFO Synthetic application started",
        "INFO Synthetic prediction completed",
        "WARNING Synthetic validation warning",
        "ERROR Synthetic inference error",
        "INFO Synthetic request completed"
    ]

    values = []

    for i, message in enumerate(messages):

        values.append([
            str(timestamp + i),
            message + " test_id=" + test_id
        ])

    payload = {
        "streams": [
            {
                "stream": {
                    "job": "loki-verification",
                    "environment": "test"
                },
                "values": values
            }
        ]
    }

    response = requests.post(
        base_url + "/loki/api/v1/push",
        json=payload,
        timeout=15
    )

    response.raise_for_status()

    assert response.status_code == 204

    test_file.write_text(json.dumps({
        "timestamp": timestamp,
        "test_id": test_id
    }))

    print("Log ingestion: OK")
    print("Logs sent:", len(messages))

else:

    print("Read-only persistence verification")

test_data = json.loads(test_file.read_text())

timestamp = test_data["timestamp"]
test_id = test_data["test_id"]

# Проверяем поиск записей через LogQL
selector = (
    '{job="loki-verification",environment="test"}'
    + ' |= "' + test_id + '"'
)

queries = [
    ("All test logs", selector, 5),
    ("INFO logs", selector + ' |= "INFO"', 3),
    ("WARNING logs", selector + ' |= "WARNING"', 1),
    ("ERROR logs", selector + ' |= "ERROR"', 1)
]

passed = 0

for name, query, expected in queries:

    for i in range(15):

        response = requests.get(
            base_url + "/loki/api/v1/query_range",
            params={
                "query": query,
                "start": str(timestamp - 1000000000),
                "end": str(time.time_ns()),
                "limit": 100
            },
            timeout=15
        )

        response.raise_for_status()

        body = response.json()

        assert body["status"] == "success"

        result = body["data"]["result"]

        count = 0

        for stream in result:
            count += len(stream["values"])

        if count == expected:
            break

        time.sleep(2)

    print("\nQuery:", name)
    print("Expected:", expected)
    print("Received:", count)

    assert count == expected

    passed += 1

    print("PASS")

# Проверяем зарегистрированные метки
response = requests.get(
    base_url + "/loki/api/v1/labels",
    params={
        "start": str(timestamp - 1000000000),
        "end": str(time.time_ns())
    },
    timeout=15
)

response.raise_for_status()

labels = response.json()["data"]

assert "job" in labels
assert "environment" in labels

print("\nAvailable labels:", labels)
print("Label discovery: OK")

print("LogQL tests:", passed, "/", len(queries))
print("All Loki verification tests passed")
