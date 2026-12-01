
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.validation import schema

# Получаем параметры запуска
parser = argparse.ArgumentParser()

parser.add_argument(
    "--new-data",
    default="data/retraining/incoming/new_data.csv"
)

parser.add_argument("--output")

args = parser.parse_args()

new_data_path = Path(args.new_data)

# Формируем результат проверки
report = {
    "available": False,
    "data_hash": None,
    "rows": 0,
    "already_processed": False,
    "retraining_required": False
}


def save_report():
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        output_path.write_text(
            json.dumps(
                report,
                indent=4,
                ensure_ascii=False
            )
        )

        print("Результат сохранен:", output_path)

state_path = Path(
    "data/retraining/registry/state.json"
)

# Проверяем наличие новых данных
if not new_data_path.is_file():

    print("Новых данных нет")
    save_report()

    raise SystemExit(0)

# Рассчитываем контрольную сумму файла
file_hash = hashlib.sha256(
    new_data_path.read_bytes()
).hexdigest()

report["available"] = True
report["data_hash"] = file_hash

print("SHA-256:", file_hash)

# Загружаем историю обработанных данных
processed_hashes = []

if state_path.is_file():

    state = json.loads(state_path.read_text())

    processed_hashes = state.get(
        "processed_data_hashes", []
    )

# Проверяем, обрабатывался ли файл ранее
if file_hash in processed_hashes:

    report["already_processed"] = True

    print("Эти данные уже обработаны")
    save_report()

    raise SystemExit(0)

# Загружаем данные
new_data = pd.read_csv(new_data_path)

train = pd.read_csv("data/processed/train.csv")
test = pd.read_csv("data/processed/test.csv")

target = "default.payment.next.month"

# Проверяем структуру
if new_data.empty:
    raise ValueError("Файл новых данных пуст")

if set(new_data.columns) != set(train.columns):
    raise ValueError("Некорректный набор столбцов")

if new_data.isna().any().any():
    raise ValueError("Обнаружены пропуски")

if not np.isfinite(new_data.to_numpy(dtype=float)).all():
    raise ValueError("Обнаружены некорректные значения")

# Проверяем данные через Pandera
new_data["LIMIT_BAL"] = new_data["LIMIT_BAL"].astype(float)

schema.validate(new_data)

# Проверяем идентификаторы клиентов
if new_data["ID"].duplicated().any():
    raise ValueError("Обнаружены повторяющиеся ID")

if new_data["ID"].isin(train["ID"]).any():
    raise ValueError("Данные пересекаются с Train")

if new_data["ID"].isin(test["ID"]).any():
    raise ValueError("Данные пересекаются с Test")

# Выводим результаты проверки
print("Новых наблюдений:", len(new_data))
print("Количество столбцов:", len(new_data.columns))
print("Доля дефолтов:", new_data[target].mean())

report["rows"] = len(new_data)
report["retraining_required"] = True

save_report()

print("Валидация новых данных пройдена")
print("Требуется переобучение")
