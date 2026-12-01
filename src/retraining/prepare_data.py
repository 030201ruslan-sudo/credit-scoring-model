
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.data.validation import schema

# Получаем каталог текущего запуска
parser = argparse.ArgumentParser()
parser.add_argument("--run-dir", required=True)
parser.add_argument("--new-data", default=None)
args = parser.parse_args()

run_dir = Path(args.run_dir)

target = "default.payment.next.month"

# Загружаем исходные выборки
train = pd.read_csv("data/processed/train.csv")
test = pd.read_csv("data/processed/test.csv")

original_count = len(train)

# Выделяем валидационную выборку до добавления новых данных
train, validation = train_test_split(
    train,
    test_size=0.2,
    random_state=42,
    stratify=train[target]
)

# Добавляем новые данные при их наличии
if args.new_data is not None:

    new_data = pd.read_csv(args.new_data)

    if set(new_data.columns) != set(train.columns):
        raise ValueError("Некорректная структура новых данных")

    if new_data.empty:
        raise ValueError("Файл новых данных пуст")

    if new_data["ID"].isin(train["ID"]).any():
        raise ValueError("Новые данные содержат известные ID")

    if new_data["ID"].isin(validation["ID"]).any():
        raise ValueError("Новые данные пересекаются с Validation")

    if new_data["ID"].isin(test["ID"]).any():
        raise ValueError("Новые данные пересекаются с тестовой выборкой")

    new_data = new_data[train.columns]

    train = pd.concat(
        [train, new_data],
        ignore_index=True
    )

# Проверяем данные
for data in [train, validation, test]:

    data["LIMIT_BAL"] = data["LIMIT_BAL"].astype(float)

    schema.validate(data)

    if data.isna().any().any():
        raise ValueError("Обнаружены пропуски")

    if not np.isfinite(data.to_numpy(dtype=float)).all():
        raise ValueError("Обнаружены некорректные значения")

    if data[target].nunique() != 2:
        raise ValueError("В данных должны быть оба класса")

if train["ID"].isin(test["ID"]).any():
    raise ValueError("Обучающие и тестовые данные пересекаются")



if train["ID"].isin(validation["ID"]).any():
    raise ValueError("Train и Validation пересекаются")

if validation["ID"].isin(test["ID"]).any():
    raise ValueError("Validation и Test пересекаются")

# Сохраняем данные отдельно от основного проекта
output_dir = run_dir / "data" / "processed"
output_dir.mkdir(parents=True, exist_ok=True)

train.to_csv(
    output_dir / "train.csv",
    index=False
)

validation.to_csv(
    output_dir / "validation.csv",
    index=False
)

test.to_csv(
    output_dir / "test.csv",
    index=False
)

print("Исходных обучающих записей:", original_count)
print("Добавлено новых записей:", len(train) + len(validation) - original_count)

print("Обучающая выборка:", train.shape)
print("Валидационная выборка:", validation.shape)
print("Контрольная выборка:", test.shape)

print("Данные для переобучения подготовлены")
