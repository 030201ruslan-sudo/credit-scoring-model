
import csv
import os
import time
from pathlib import Path

from prometheus_client import Gauge, start_http_server

# Настройки сервера метрик
folder = Path(os.getenv(
    "MONITORING_REPORTS_DIR",
    "data/monitoring/reports"
))

host = os.getenv("EXPORTER_HOST", "127.0.0.1")
port = int(os.getenv("EXPORTER_PORT", "8002"))

# Метрики Data Drift
data_drift_detected = Gauge(
    "ml_data_drift_detected",
    "Data drift detection status",
    ["scenario"]
)

data_drift_share = Gauge(
    "ml_data_drift_share",
    "Share of drifted features",
    ["scenario"]
)

drifted_features = Gauge(
    "ml_drifted_features",
    "Number of drifted features",
    ["scenario"]
)

# Метрики Prediction Drift
prediction_drift_score = Gauge(
    "ml_prediction_drift_score",
    "Prediction drift score",
    ["scenario", "column"]
)

prediction_drift_detected = Gauge(
    "ml_prediction_drift_detected",
    "Prediction drift detection status",
    ["scenario"]
)

prediction_drift_threshold = Gauge(
    "ml_prediction_drift_threshold",
    "Prediction drift threshold",
    ["scenario", "column"]
)

# Метрики Concept Drift
concept_drift_detected = Gauge(
    "ml_concept_drift_detected",
    "Concept drift detection status",
    ["scenario"]
)

concept_drift_p_value = Gauge(
    "ml_concept_drift_p_value",
    "McNemar test p-value",
    ["scenario"]
)

# Метрики качества модели
quality_metrics = {}

for name in [
    "roc_auc",
    "accuracy",
    "precision",
    "recall",
    "f1",
    "log_loss",
    "roc_auc_drop"
]:

    quality_metrics[name] = Gauge(
        f"ml_model_{name}",
        f"Model quality metric: {name}",
        ["scenario"]
    )

performance_decay = Gauge(
    "ml_model_performance_decay",
    "Model performance decay status",
    ["scenario"]
)

last_run = Gauge(
    "ml_monitoring_last_run_timestamp_seconds",
    "Timestamp of the oldest summary report"
)

# Загружаем результаты Data Drift
with open(
    folder / "data_drift_summary.csv",
    encoding="utf-8"
) as file:

    for row in csv.DictReader(file):

        scenario = row["scenario"]

        data_drift_detected.labels(scenario).set(
            int(row["drift_detected"] == "True")
        )

        data_drift_share.labels(scenario).set(
            float(row["drift_share"])
        )

        drifted_features.labels(scenario).set(
            int(row["drifted_columns"])
        )

# Загружаем результаты Prediction Drift
prediction_counts = {}
prediction_totals = {}

with open(
    folder / "prediction_drift_summary.csv",
    encoding="utf-8"
) as file:

    for row in csv.DictReader(file):

        scenario = row["scenario"]
        column = row["column"]

        score = float(row["drift_score"])
        threshold = float(row["threshold"])

        prediction_drift_score.labels(
            scenario, column
        ).set(score)

        prediction_drift_threshold.labels(
            scenario, column
        ).set(threshold)

        if scenario not in prediction_counts:
            prediction_counts[scenario] = 0
            prediction_totals[scenario] = 0

        prediction_totals[scenario] += 1

        if score >= threshold:
            prediction_counts[scenario] += 1

for scenario, count in prediction_counts.items():

    share = (
        count
        / prediction_totals[scenario]
    )

    prediction_drift_detected.labels(scenario).set(
        int(share >= 0.5)
    )

# Загружаем результаты Concept Drift
with open(
    folder / "concept_drift_summary.csv",
    encoding="utf-8"
) as file:

    for row in csv.DictReader(file):

        concept_drift_detected.labels(
            "concept_drift"
        ).set(
            int(row["concept_drift_detected"] == "True")
        )

        concept_drift_p_value.labels(
            "concept_drift"
        ).set(
            float(row["p_value"])
        )

# Загружаем метрики качества модели
with open(
    folder / "model_performance_summary.csv",
    encoding="utf-8"
) as file:

    for row in csv.DictReader(file):

        scenario = row["scenario"]

        for name, metric in quality_metrics.items():

            metric.labels(scenario).set(
                float(row[name])
            )

        performance_decay.labels(scenario).set(
            int(row["performance_decay"] == "True")
        )

# Сохраняем время формирования отчетов
timestamps = []

for name in [
    "data_drift_summary.csv",
    "prediction_drift_summary.csv",
    "concept_drift_summary.csv",
    "model_performance_summary.csv"
]:

    timestamps.append(
        (folder / name).stat().st_mtime
    )

timestamp = os.getenv("MONITORING_RUN_TIMESTAMP")

if timestamp is not None:
    last_run.set(float(timestamp))
else:
    last_run.set(min(timestamps))

# Запускаем сервер метрик
start_http_server(port, addr=host)

print(
    f"Сервер ML-метрик запущен: {host}:{port}",
    flush=True
)

print("Метрики мониторинга загружены", flush=True)

while True:
    time.sleep(60)
