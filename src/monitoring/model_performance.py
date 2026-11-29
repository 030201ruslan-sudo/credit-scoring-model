
from pathlib import Path

import pandas as pd
from evidently import DataDefinition, Dataset, Report
from evidently.core.datasets import BinaryClassification
from evidently.presets import ClassificationPreset
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)

# Загружаем эталон качества модели
reference = pd.read_csv(
    "data/monitoring/predictions/current_normal.csv"
)

reference_auc = roc_auc_score(
    reference["target"],
    reference["probability"]
)

# Определяем данные классификации
definition = DataDefinition(
    numerical_columns=["probability"],
    categorical_columns=["target", "prediction"],
    classification=[
        BinaryClassification(
            target="target",
            prediction_probas="probability",
            pos_label=1
        )
    ]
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
folder.mkdir(parents=True, exist_ok=True)

results = []

# Оцениваем качество модели
for scenario in scenarios:

    print("\nСценарий:", scenario)

    current = pd.read_csv(
        f"data/monitoring/predictions/current_{scenario}.csv"
    )

    y = current["target"]
    predictions = current["prediction"]
    probabilities = current["probability"]

    roc_auc = roc_auc_score(y, probabilities)
    accuracy = accuracy_score(y, predictions)
    precision = precision_score(y, predictions, zero_division=0)
    recall = recall_score(y, predictions, zero_division=0)
    f1 = f1_score(y, predictions, zero_division=0)
    loss = log_loss(y, probabilities)

    auc_drop = reference_auc - roc_auc

    performance_decay = auc_drop > 0.05

    results.append({
        "scenario": scenario,
        "roc_auc": roc_auc,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "log_loss": loss,
        "roc_auc_drop": auc_drop,
        "performance_decay": performance_decay
    })

    print("ROC-AUC:", round(roc_auc, 4))
    print("Accuracy:", round(accuracy, 4))
    print("Precision:", round(precision, 4))
    print("Recall:", round(recall, 4))
    print("F1:", round(f1, 4))
    print("Log Loss:", round(loss, 4))
    print("Снижение ROC-AUC:", round(auc_drop, 4))
    print("Деградация модели:", performance_decay)

    # Формируем отчет Evidently
    current_data = Dataset.from_pandas(
        current,
        data_definition=definition
    )

    report = Report([
        ClassificationPreset(
            probas_threshold=0.5
        )
    ])

    result = report.run(
        reference_data=reference_data,
        current_data=current_data
    )

    result.save_html(
        str(folder / f"model_performance_{scenario}.html")
    )

# Сохраняем результаты
summary = pd.DataFrame(results)

summary.to_csv(
    folder / "model_performance_summary.csv",
    index=False
)

print("\nРезультаты мониторинга качества:")
print(summary.round(4).to_string(index=False))

print("\nОтчеты о качестве модели сохранены")
