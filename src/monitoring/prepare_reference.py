
from pathlib import Path

import pandas as pd

# Загружаем обучающую выборку
train = pd.read_csv("data/processed/train.csv")

# Исключаем идентификатор клиента
reference = train.drop(columns=["ID"])

# Разделяем признаки по типам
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

target = "default.payment.next.month"

# Проверяем структуру эталонных данных
if not (len(reference) == 24000):
    raise ValueError('Не выполнено условие: len(reference) == 24000')

if not (set(reference.columns) == set(numerical_columns + categorical_columns + [target])):
    raise ValueError('Не выполнено условие: set(reference.columns) == set(numerical_columns + categorical_columns + [target])')

if not (reference.isna().sum().sum() == 0):
    raise ValueError('Не выполнено условие: reference.isna().sum().sum() == 0')

# Сохраняем эталонную выборку
folder = Path("data/monitoring")
folder.mkdir(parents=True, exist_ok=True)

reference.to_csv(
    folder / "reference.csv",
    index=False
)

print("Размер эталонной выборки:", reference.shape)
print("Числовых признаков:", len(numerical_columns))
print("Категориальных признаков:", len(categorical_columns))
print("Всего входных признаков:", len(numerical_columns + categorical_columns))
print("Пропусков:", reference.isna().sum().sum())

print("\nРаспределение целевой переменной:")
print(reference[target].value_counts())

print("\nДоля дефолтов:", round(reference[target].mean() * 100, 2), "%")

print("\nЭталонная выборка сохранена")
