
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

# Получаем параметры запуска
parser = argparse.ArgumentParser()

parser.add_argument("--run-dir", required=True)

parser.add_argument(
    "--state",
    default="data/retraining/registry/state.json"
)

args = parser.parse_args()

run_dir = Path(args.run_dir)
state_path = Path(args.state)

# Загружаем решение о переобучении
decision = json.loads(
    (run_dir / "retraining_decision.json").read_text()
)

if decision["retraining_required"] is not True:
    raise ValueError("Переобучение не требуется")

# Загружаем исходные данные
train = pd.read_csv("data/processed/train.csv")
test = pd.read_csv("data/processed/test.csv")

target = "default.payment.next.month"

# Загружаем историю обработанных данных
batches = []

if state_path.is_file():

    state = json.loads(state_path.read_text())

    batches = state.get("data_batches", []).copy()

# Добавляем текущий файл
if decision["new_data_trigger"]:

    batches.append({
        "path": decision["new_data_path"],
        "sha256": decision["new_data_hash"]
    })

# Загружаем все ранее поступившие данные
datasets = []
hashes = []

for batch in batches:

    path = Path(batch["path"])

    file_hash = hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

    if file_hash != batch["sha256"]:
        raise ValueError("Контрольная сумма файла изменилась")

    if file_hash in hashes:
        raise ValueError("Обнаружен повторяющийся файл")

    hashes.append(file_hash)

    data = pd.read_csv(path)

    if data.empty:
        raise ValueError("Обнаружен пустой набор данных")

    if set(data.columns) != set(train.columns):
        raise ValueError("Некорректный набор столбцов")

    data = data[train.columns]

    datasets.append(data)

    print("Загружено:", path)
    print("Наблюдений:", len(data))

# Объединяем поступившие данные
output_path = run_dir / "accumulated_data.csv"

if datasets:

    accumulated = pd.concat(
        datasets,
        ignore_index=True
    )

    if accumulated.isna().any().any():
        raise ValueError("Обнаружены пропуски")

    if not np.isfinite(
        accumulated.to_numpy(dtype=float)
    ).all():
        raise ValueError("Некорректные значения")

    if accumulated["ID"].duplicated().any():
        raise ValueError("Повторяющиеся ID в новых данных")

    if accumulated["ID"].isin(train["ID"]).any():
        raise ValueError("Пересечение с исходным Train")

    if accumulated["ID"].isin(test["ID"]).any():
        raise ValueError("Пересечение с исходным Test")

    if not accumulated[target].isin([0, 1]).all():
        raise ValueError("Некорректная целевая переменная")

    # Проверяем дублирование входных признаков
    feature_columns = train.drop(
        columns=["ID", target]
    ).columns.tolist()

    if accumulated.duplicated(
        subset=feature_columns
    ).any():
        raise ValueError("Повторяющиеся признаки в новых данных")

    original_features = pd.concat(
        [train[feature_columns], test[feature_columns]],
        ignore_index=True
    ).drop_duplicates()

    overlap = accumulated[feature_columns].merge(
        original_features,
        on=feature_columns,
        how="inner"
    )

    if not overlap.empty:
        raise ValueError("Признаки совпадают с исходными данными")

    accumulated.to_csv(
        output_path,
        index=False
    )

    rows = len(accumulated)

    print("Накоплено наблюдений:", rows)
    print("Данные сохранены:", output_path)

else:

    rows = 0

    print("Накопленных данных нет")

# Сохраняем информацию о накопленных данных
report = {
    "batches": batches,
    "batch_count": len(batches),
    "rows": rows,
    "training_data_path": (
        str(output_path) if datasets else None
    )
}

(run_dir / "accumulation_report.json").write_text(
    json.dumps(
        report,
        indent=4,
        ensure_ascii=False
    )
)

print("Количество наборов:", len(batches))
print("Накопление данных завершено")
