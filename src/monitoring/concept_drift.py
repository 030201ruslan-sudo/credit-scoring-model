
from pathlib import Path

import pandas as pd
from scipy.stats import binomtest
from sklearn.metrics import roc_auc_score

# Загружаем прогнозы
normal = pd.read_csv(
    "data/monitoring/predictions/current_normal.csv"
)

concept = pd.read_csv(
    "data/monitoring/predictions/current_concept_drift.csv"
)

# Проверяем совпадение прогнозов
pd.testing.assert_series_equal(
    normal["probability"],
    concept["probability"]
)

pd.testing.assert_series_equal(
    normal["prediction"],
    concept["prediction"]
)

# Сравниваем качество прогнозов
normal_correct = normal["prediction"] == normal["target"]

concept_correct = concept["prediction"] == concept["target"]

b = (normal_correct & ~concept_correct).sum()
c = (~normal_correct & concept_correct).sum()

# Выполняем точный тест Мак-Немара
if b + c > 0:
    p_value = binomtest(
        int(b),
        int(b + c),
        p=0.5
    ).pvalue
else:
    p_value = 1.0

# Сравниваем ROC-AUC
normal_auc = roc_auc_score(
    normal["target"],
    normal["probability"]
)

concept_auc = roc_auc_score(
    concept["target"],
    concept["probability"]
)

auc_drop = normal_auc - concept_auc

# Проверяем изменение качества
concept_drift_detected = (
    p_value < 0.05 and auc_drop > 0.05
)

print("ROC-AUC Normal:", round(normal_auc, 4))
print("ROC-AUC Concept Drift:", round(concept_auc, 4))
print("Снижение ROC-AUC:", round(auc_drop, 4))

print("\nПравильные прогнозы стали ошибочными:", b)
print("Ошибочные прогнозы стали правильными:", c)

print("\np-value:", p_value)
print("Признак Concept Drift:", concept_drift_detected)

# Сравниваем долю дефолтов по группам риска
bins = [0, 0.2, 0.4, 0.6, 0.8, 1.0]

normal["risk_group"] = pd.cut(
    normal["probability"],
    bins=bins,
    include_lowest=True
)

concept["risk_group"] = pd.cut(
    concept["probability"],
    bins=bins,
    include_lowest=True
)

comparison = pd.DataFrame({
    "clients": normal.groupby(
        "risk_group", observed=True
    )["target"].count(),

    "normal_default_rate": normal.groupby(
        "risk_group", observed=True
    )["target"].mean(),

    "concept_default_rate": concept.groupby(
        "risk_group", observed=True
    )["target"].mean()
})

print("\nДоля дефолтов по группам риска:")
print(comparison.round(4))

# Сохраняем результаты
folder = Path("data/monitoring/reports")
folder.mkdir(parents=True, exist_ok=True)

comparison.to_csv(
    folder / "concept_drift_risk_groups.csv"
)

summary = pd.DataFrame([{
    "normal_roc_auc": normal_auc,
    "concept_roc_auc": concept_auc,
    "roc_auc_drop": auc_drop,
    "p_value": p_value,
    "concept_drift_detected": concept_drift_detected
}])

summary.to_csv(
    folder / "concept_drift_summary.csv",
    index=False
)

print("\nРезультаты Concept Drift сохранены")
