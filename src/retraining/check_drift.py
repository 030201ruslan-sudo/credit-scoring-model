
import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from evidently import DataDefinition, Dataset, Report
from evidently.presets import DataDriftPreset

# Получаем параметры запуска
parser = argparse.ArgumentParser()

parser.add_argument("--current-data", required=True)
parser.add_argument("--output-dir", required=True)

args = parser.parse_args()

current_path = Path(args.current_data)
output_dir = Path(args.output_dir)

reference_path = Path("data/processed/train.csv")

# Загружаем данные
reference = pd.read_csv(reference_path)
current = pd.read_csv(current_path)

target = "default.payment.next.month"

# Исключаем ID и целевую переменную
reference = reference.drop(
    columns=["ID", target],
    errors="ignore"
)

current = current.drop(
    columns=["ID", target],
    errors="ignore"
)

# Проверяем структуру данных
if set(reference.columns) != set(current.columns):
    raise ValueError("Наборы признаков не совпадают")

if len(current) < 100:
    raise ValueError("Недостаточно данных для мониторинга")

current = current[reference.columns]

for data in [reference, current]:

    if data.isna().any().any():
        raise ValueError("Обнаружены пропуски")

    if not np.isfinite(data.to_numpy(dtype=float)).all():
        raise ValueError("Обнаружены некорректные значения")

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

current_data = Dataset.from_pandas(
    current,
    data_definition=definition
)

# Проверяем Data Drift
threshold = 0.5

report = Report([
    DataDriftPreset(drift_share=threshold)
])

result = report.run(
    reference_data=reference_data,
    current_data=current_data
)

# Получаем результаты Evidently
count = None
share = None

for metric in result.dict()["metrics"]:

    if metric["metric_name"].startswith("DriftedColumnsCount"):

        count = int(metric["value"]["count"])
        share = float(metric["value"]["share"])

if count is None or share is None:
    raise ValueError("Метрика Data Drift не найдена")

if not np.isfinite(share) or not 0 <= share <= 1:
    raise ValueError("Некорректная доля дрифта")

if not 0 <= count <= len(reference.columns):
    raise ValueError("Некорректное количество признаков")

drift_detected = share >= threshold

# Рассчитываем контрольные суммы
current_hash = hashlib.sha256(
    current_path.read_bytes()
).hexdigest()

reference_hash = hashlib.sha256(
    reference_path.read_bytes()
).hexdigest()

# Формируем итоговый отчет
summary = {
    "checked_at": datetime.now(UTC).isoformat(),
    "current_data": str(current_path),
    "current_data_hash": current_hash,
    "reference_data_hash": reference_hash,
    "reference_rows": len(reference),
    "current_rows": len(current),
    "drifted_columns": count,
    "total_columns": len(reference.columns),
    "drift_share": share,
    "threshold": threshold,
    "data_drift_detected": drift_detected
}

# Сохраняем результаты
output_dir.mkdir(parents=True, exist_ok=True)

result.save_html(
    str(output_dir / "data_drift.html")
)

(output_dir / "data_drift.json").write_text(
    json.dumps(
        summary,
        indent=4,
        ensure_ascii=False
    )
)

for name, value in summary.items():
    print(name, ":", value)

if drift_detected:
    print("Data Drift обнаружен")
else:
    print("Data Drift не обнаружен")

print("Проверка Data Drift завершена")
