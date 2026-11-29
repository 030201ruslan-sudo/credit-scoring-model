
from pathlib import Path

import pandas as pd
from evidently import DataDefinition, Dataset, Report
from evidently.presets import DataDriftPreset

# Загружаем эталонные данные
reference = pd.read_csv("data/monitoring/reference.csv")

target = "default.payment.next.month"

reference = reference.drop(columns=[target])

# Определяем типы признаков
numerical_columns = [
    "LIMIT_BAL",
    "AGE",
    "BILL_AMT1",
    "BILL_AMT2",
    "BILL_AMT3",
    "BILL_AMT4",
    "BILL_AMT5",
    "BILL_AMT6",
    "PAY_AMT1",
    "PAY_AMT2",
    "PAY_AMT3",
    "PAY_AMT4",
    "PAY_AMT5",
    "PAY_AMT6"
]

categorical_columns = [
    "SEX",
    "EDUCATION",
    "MARRIAGE",
    "PAY_0",
    "PAY_2",
    "PAY_3",
    "PAY_4",
    "PAY_5",
    "PAY_6"
]

definition = DataDefinition(
    numerical_columns=numerical_columns,
    categorical_columns=categorical_columns
)

reference_data = Dataset.from_pandas(
    reference,
    data_definition=definition
)

# Определяем сценарии мониторинга
scenarios = [
    "normal",
    "data_drift",
    "concept_drift"
]

folder = Path("data/monitoring/reports")
folder.mkdir(parents=True, exist_ok=True)

results = []

# Проверяем каждый сценарий
for scenario in scenarios:

    print("\nСценарий:", scenario)

    current = pd.read_csv(
        f"data/monitoring/current_{scenario}.csv"
    )

    current = current.drop(columns=[target])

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

    # Сохраняем HTML-отчет
    result.save_html(
        str(folder / f"data_drift_{scenario}.html")
    )

    # Получаем количество изменившихся признаков
    for metric in result.dict()["metrics"]:

        if metric["metric_name"].startswith("DriftedColumnsCount"):

            count = int(metric["value"]["count"])
            share = float(metric["value"]["share"])

    drift_detected = share >= 0.5

    results.append({
        "scenario": scenario,
        "drifted_columns": count,
        "total_columns": len(reference.columns),
        "drift_share": share,
        "drift_detected": drift_detected
    })

    print("Признаков с дрифтом:", count)
    print("Всего признаков:", len(reference.columns))
    print("Доля дрифта:", round(share * 100, 2), "%")
    print("Data Drift обнаружен:", drift_detected)

# Сохраняем общие результаты
summary = pd.DataFrame(results)

summary.to_csv(
    folder / "data_drift_summary.csv",
    index=False
)

print("\nРезультаты мониторинга:")
print(summary.to_string(index=False))

print("\nОтчеты сохранены")
