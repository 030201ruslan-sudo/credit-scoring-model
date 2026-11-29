
import math

import requests

url = "http://127.0.0.1:9090/api/v1/query"

# Проверяем значения метрик
checks = [
    (
        'up{job="ml-monitoring-exporter"}',
        1
    ),
    (
        'count({__name__=~"ml_.*",environment="experiment"})',
        51
    ),
    (
        'ml_data_drift_detected{scenario="normal",environment="experiment"}',
        0
    ),
    (
        'ml_data_drift_detected{scenario="data_drift",environment="experiment"}',
        1
    ),
    (
        'ml_data_drift_share{scenario="data_drift",environment="experiment"}',
        14 / 23
    ),
    (
        'ml_drifted_features{scenario="data_drift",environment="experiment"}',
        14
    ),
    (
        'sum(ml_prediction_drift_detected{environment="experiment"})',
        0
    ),
    (
        'ml_concept_drift_detected{scenario="concept_drift",environment="experiment"}',
        1
    ),
    (
        'ml_model_roc_auc{scenario="normal",environment="experiment"}',
        0.7635505221598011
    ),
    (
        'ml_model_roc_auc{scenario="data_drift",environment="experiment"}',
        0.7558658818775016
    ),
    (
        'ml_model_roc_auc{scenario="concept_drift",environment="experiment"}',
        0.5021202789002093
    ),
    (
        'ml_model_roc_auc_drop{scenario="concept_drift",environment="experiment"}',
        0.26143024325959185
    ),
    (
        'ml_model_f1{scenario="normal",environment="experiment"}',
        0.46698564593301434
    ),
    (
        'ml_model_f1{scenario="concept_drift",environment="experiment"}',
        0.15789473684210525
    ),
    (
        'ml_model_performance_decay{scenario="normal",environment="experiment"}',
        0
    ),
    (
        'ml_model_performance_decay{scenario="data_drift",environment="experiment"}',
        0
    ),
    (
        'ml_model_performance_decay{scenario="concept_drift",environment="experiment"}',
        1
    ),
    (
        'count({__name__=~"ml_.*",environment=~"production|staging"}) or vector(0)',
        0
    )
]

for query, expected in checks:

    response = requests.get(
        url,
        params={"query": query},
        timeout=10
    )

    response.raise_for_status()

    data = response.json()

    assert data["status"] == "success"

    result = data["data"]["result"]

    assert len(result) == 1

    value = float(result[0]["value"][1])

    assert math.isfinite(value)

    assert math.isclose(
        value,
        expected,
        rel_tol=1e-8,
        abs_tol=1e-10
    )

    print(query)
    print("Значение:", value, "- OK\n")

# Проверяем возраст результатов мониторинга
response = requests.get(
    url,
    params={
        "query": (
            "time() - "
            'ml_monitoring_last_run_timestamp_seconds{environment="experiment"}'
        )
    },
    timeout=10
)

response.raise_for_status()

result = response.json()["data"]["result"]

assert len(result) == 1

age = float(result[0]["value"][1])

assert math.isfinite(age)
assert age >= 0

print("Возраст отчетов:", round(age / 3600, 2), "часов")

print("\nПроверено контрольных запросов:", len(checks))
print("Все проверки ML-метрик Prometheus пройдены")
