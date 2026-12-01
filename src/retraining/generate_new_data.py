
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

# Загружаем обучающие данные
train = pd.read_csv("data/processed/train.csv")
test = pd.read_csv("data/processed/test.csv")

# Сохраняем исходные данные для проверки совпадений
original = pd.concat(
    [train, test],
    ignore_index=True
)

# Используем только обучающую часть данных
train, validation = train_test_split(
    train,
    test_size=0.2,
    random_state=42,
    stratify=train["default.payment.next.month"]
)

# Выбираем 1000 наблюдений для симуляции
new_data = train.sample(
    n=1100,
    random_state=42
).copy()

# Создаем новые идентификаторы
max_id = max(
    train["ID"].max(),
    validation["ID"].max(),
    test["ID"].max()
)

new_data["ID"] = range(
    max_id + 1,
    max_id + len(new_data) + 1
)

# Имитируем изменения данных
new_data["LIMIT_BAL"] = (
    new_data["LIMIT_BAL"] * 1.1
).round(2)

new_data["AGE"] = (
    new_data["AGE"] + 1
).clip(upper=100)

# Исключаем совпадения по входным признакам
features = original.drop(
    columns=["ID", "default.payment.next.month"]
).columns.tolist()

new_data = new_data.drop_duplicates(
    subset=features
)

overlap = new_data[["ID"] + features].merge(
    original[features].drop_duplicates(),
    on=features,
    how="inner"
)

new_data = new_data[
    ~new_data["ID"].isin(overlap["ID"])
]

print("Исключено совпадений:", overlap["ID"].nunique())

if len(new_data) < 1000:
    raise ValueError("Недостаточно уникальных наблюдений")

new_data = new_data.head(1000).copy()

new_data["ID"] = range(
    max_id + 1,
    max_id + len(new_data) + 1
)

# Сохраняем новые данные
output_path = Path(
    "data/retraining/incoming/new_data.csv"
)

output_path.parent.mkdir(
    parents=True,
    exist_ok=True
)

if output_path.exists():
    raise FileExistsError("Входящий файл уже существует")

new_data.to_csv(
    output_path,
    index=False
)

print("Синтетические данные созданы")
print("Размер:", new_data.shape)
print("Минимальный ID:", new_data["ID"].min())
print("Максимальный ID:", new_data["ID"].max())

print(
    "Доля дефолтов:",
    new_data["default.payment.next.month"].mean()
)

print("Файл сохранен:", output_path)
