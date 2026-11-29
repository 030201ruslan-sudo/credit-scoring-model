import argparse
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from src.models.ab_router import get_model_version

parser = argparse.ArgumentParser()
parser.add_argument("--limit", type=int, default=6000)
args = parser.parse_args()

assert 1 <= args.limit <= 6000

url = "http://127.0.0.1:18080"

output_dir = Path("data/monitoring/ab")
output_dir.mkdir(parents=True, exist_ok=True)

# Получаем API-ключ из Staging
api_key = subprocess.check_output(
    [
        "kubectl", "exec",
        "-n", "credit-scoring-staging",
        "deployment/credit-scoring-backend",
        "--", "python", "-c",
        "import os; print(os.environ['API_KEY'])"
    ],
    text=True
).strip()

assert api_key

# Загружаем тестовые данные
df = pd.read_csv("data/processed/test.csv")

assert df.shape == (6000, 25)
assert df["ID"].nunique() == 6000

target = "default.payment.next.month"

df = df.sample(frac=1, random_state=42)
df = df.head(args.limit)

results = []

print("Количество клиентов:", len(df))

with requests.Session() as session:

    session.headers.update({"x-api-key": api_key})

    response = session.get(
        url + "/health",
        timeout=10
    )

    response.raise_for_status()

    # Отправляем запросы в API
    start = time.perf_counter()

    for i, (_, row) in enumerate(df.iterrows(), start=1):

        client_id = int(row["ID"])
        actual = int(row[target])

        expected_version = get_model_version(client_id)

        payload = row.drop(["ID", target]).to_dict()
        payload["client_id"] = client_id

        prediction = None
        probability = None
        status = 0
        error = ""

        request_start = time.perf_counter()

        try:

            response = session.post(
                url + "/predict/ab",
                json=payload,
                timeout=15
            )

            status = response.status_code
            response.raise_for_status()

            result = response.json()

            assert result["model_version"] == expected_version

            prediction = int(result["default_prediction"])

            probability = float(result["default_probability"])

            assert prediction in [0, 1]
            assert np.isfinite(probability)
            assert 0 <= probability <= 1
            assert prediction == int(probability >= 0.5)

        except (
            requests.RequestException,
            ValueError,
            KeyError,
            AssertionError
        ) as exc:

            error = type(exc).__name__
            prediction = None
            probability = None

        latency = (time.perf_counter() - request_start) * 1000

        results.append({
            "client_id": client_id,
            "model_version": expected_version,
            "target": actual,
            "prediction": prediction,
            "probability": probability,
            "latency_ms": latency,
            "status_code": status,
            "error": error
        })

        if i % 100 == 0 or i == len(df):

            print("Обработано:", i, "/", len(df), flush=True)

    elapsed = time.perf_counter() - start

# Сохраняем результаты
results = pd.DataFrame(results)

if args.limit == 6000:
    output_path = output_dir / "ab_results.csv"
else:
    output_path = output_dir / "ab_pilot_results.csv"

results.to_csv(output_path, index=False)

successful = results[results["error"] == ""]

print("\n=== Результаты эксперимента ===")

print("Всего запросов:", len(results))
print("Успешных:", len(successful))
print("Ошибок:", len(results) - len(successful))
print("Время выполнения, сек.:", round(elapsed, 3))

print("\nРаспределение клиентов:")

print(results["model_version"].value_counts())

print("\nСреднее время HTTP-запроса, мс:")

print(
    successful.groupby("model_version")["latency_ms"]
    .mean()
    .round(4)
)

print("\nРезультаты сохранены:", output_path)

assert results["client_id"].nunique() == len(df)
assert len(results) == len(df)
assert len(successful) == len(df), "Обнаружены ошибки запросов"

print("Эксперимент успешно завершен")