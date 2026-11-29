
from pathlib import Path

import numpy as np
import pandas as pd
from evidently import DataDefinition, Dataset, Report
from evidently.presets import DataDriftPreset

# Загружаем эталонные прогнозы
reference = pd.read_csv(
    "data/monitoring/predictions/reference.csv"
)

columns = ["prediction", "probability"]

reference = reference[columns]

# Определяем типы данных
definition = DataDefinition(
    numerical_columns=["probability"],
    categorical_columns=["prediction"]
)

reference_data = Dataset.from_pandas(
    reference,
    data_definition=definition
)

scenarios = [
    "normal",
    "data_drift",
    "concept_drift"
]

folder = Path("data/monitoring/reports")

results = []

# Проверяем распределения прогнозов
for scenario in scenarios:

    print("\nСценарий:", scenario)

    current = pd.read_csv(
        f"data/monitoring/predictions/current_{scenario}.csv"
    )

    current = current[columns]

    current_data = Dataset.from_pandas(
        current,
        data_definition=definition
    )

    report = Report([
        DataDriftPreset(drift_share=0.5)
    ])

    result = report.run(
        reference_data=reference_data,
        current_data=current_data
    )

    result.save_html(
        str(folder / f"prediction_drift_{scenario}.html")
    )

    # Получаем метрики дрифта
    for metric in result.dict()["metrics"]:

        if metric["metric_name"].startswith("ValueDrift"):

            config = metric["config"]

            value = float(metric["value"])

            if not (np.isfinite(value)):
                raise ValueError('Не выполнено условие: np.isfinite(value)')

            results.append({
                "scenario": scenario,
                "column": config["column"],
                "method": config["method"],
                "threshold": config["threshold"],
                "drift_score": value
            })

            print("Признак:", config["column"])
            print("Метод:", config["method"])
            print("Порог:", config["threshold"])
            print("Значение:", round(value, 6))

        if metric["metric_name"].startswith("DriftedColumnsCount"):

            count = int(metric["value"]["count"])
            share = float(metric["value"]["share"])

            print("Признаков с дрифтом:", count)
            print("Доля дрифта:", round(share * 100, 2), "%")
            print("Prediction Drift:", share >= 0.5)

# Сохраняем результаты
summary = pd.DataFrame(results)

summary.to_csv(
    folder / "prediction_drift_summary.csv",
    index=False
)

print("\nРезультаты мониторинга прогнозов:")
print(summary.to_string(index=False))

print("\nОтчеты сохранены")
