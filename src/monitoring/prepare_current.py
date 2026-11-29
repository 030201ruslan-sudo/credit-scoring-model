
from pathlib import Path

import pandas as pd

# Загружаем тестовую выборку
test = pd.read_csv("data/processed/test.csv")

target = "default.payment.next.month"

current_normal = test.drop(columns=["ID"])

# Создаем данные с измененными признаками
current_data_drift = current_normal.copy()

current_data_drift["LIMIT_BAL"] *= 2
current_data_drift["AGE"] += 10

for i in range(1, 7):
    current_data_drift[f"BILL_AMT{i}"] *= 2
    current_data_drift[f"PAY_AMT{i}"] *= 0.3

# Создаем искусственный Concept Drift
current_concept_drift = current_normal.copy()

current_concept_drift[target] = (
    current_normal[target]
    .sample(frac=1, random_state=42)
    .to_numpy()
)

# Сохраняем данные
folder = Path("data/monitoring")
folder.mkdir(parents=True, exist_ok=True)

current_normal.to_csv(
    folder / "current_normal.csv",
    index=False
)

current_data_drift.to_csv(
    folder / "current_data_drift.csv",
    index=False
)

current_concept_drift.to_csv(
    folder / "current_concept_drift.csv",
    index=False
)

print("Обычные данные:", current_normal.shape)
print("Data Drift:", current_data_drift.shape)
print("Concept Drift:", current_concept_drift.shape)

print("\nСредние значения признаков:")

columns = ["AGE", "LIMIT_BAL", "BILL_AMT1", "PAY_AMT1"]

comparison = pd.DataFrame({
    "Normal": current_normal[columns].mean(),
    "Data Drift": current_data_drift[columns].mean(),
    "Concept Drift": current_concept_drift[columns].mean()
})

print(comparison.round(2))

changed_targets = (
    current_normal[target] != current_concept_drift[target]
).sum()

print("\nИзмененных целевых значений:", changed_targets)

print("\nДоля дефолтов:")
print("Normal:", round(current_normal[target].mean() * 100, 2))
print("Data Drift:", round(current_data_drift[target].mean() * 100, 2))
print("Concept Drift:", round(current_concept_drift[target].mean() * 100, 2))

print("\nТекущие данные сохранены")
