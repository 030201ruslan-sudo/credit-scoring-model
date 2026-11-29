from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

output_dir = Path("data/monitoring/ab")

df = pd.read_csv(output_dir / "ab_results.csv")

if not (len(df) == 6000):
    raise ValueError('Не выполнено условие: len(df) == 6000')
if not (df['client_id'].nunique() == 6000):
    raise ValueError("Не выполнено условие: df['client_id'].nunique() == 6000")

results = []
confusion_results = []

# Рассчитываем метрики каждой модели
for version in ["A", "B"]:

    group = df[df["model_version"] == version]

    successful = group[
        (group["status_code"] == 200)
        & group["error"].isna()
    ]

    y = successful["target"]
    predictions = successful["prediction"]
    probabilities = successful["probability"]
    latency = successful["latency_ms"]

    errors = len(group) - len(successful)

    accuracy = accuracy_score(y, predictions)

    precision = precision_score(y, predictions)

    recall = recall_score(y, predictions)

    f1 = f1_score(y, predictions)

    auc = roc_auc_score(y, probabilities)

    loss = log_loss(y, probabilities)

    results.append({
        "model_version": version,
        "requests": len(group),
        "successful": len(successful),
        "errors": errors,
        "error_rate": errors / len(group),
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "roc_auc": auc,
        "log_loss": loss,
        "latency_mean_ms": latency.mean(),
        "latency_p50_ms": latency.quantile(0.50),
        "latency_p95_ms": latency.quantile(0.95),
        "latency_p99_ms": latency.quantile(0.99),
        "latency_max_ms": latency.max()
    })

    # Матрица ошибок
    matrix = confusion_matrix(
        y, predictions, labels=[0, 1]
    )

    tn, fp, fn, tp = matrix.ravel()

    confusion_results.append({
        "model_version": version,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp
    })

    print("\nМодель:", version)
    print("Количество наблюдений:", len(group))
    print("ROC-AUC:", round(auc, 6))
    print("Accuracy:", round(accuracy, 6))
    print("Precision:", round(precision, 6))
    print("Recall:", round(recall, 6))
    print("F1-score:", round(f1, 6))
    print("Log Loss:", round(loss, 6))

    print("\nМатрица ошибок:")
    print(matrix)

# Сохраняем агрегированные результаты
summary = pd.DataFrame(results)

confusion_summary = pd.DataFrame(confusion_results)

summary.to_csv(
    output_dir / "ab_summary.csv",
    index=False
)

confusion_summary.to_csv(
    output_dir / "ab_confusion_matrix.csv",
    index=False
)

print("\n=== Итоговые метрики ===")

print(summary.T.round(6))

# Сравниваем качество моделей
quality_metrics = [
    "accuracy",
    "precision",
    "recall",
    "f1",
    "roc_auc"
]

summary.set_index("model_version")[
    quality_metrics
].T.plot(
    kind="bar",
    figsize=(10, 6)
)

plt.title("A/B Testing - Model Quality")
plt.ylabel("Score")
plt.xlabel("Metric")
plt.ylim(0, 1)
plt.xticks(rotation=0)
plt.legend(title="Model")
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()

plt.savefig(
    output_dir / "ab_quality.png",
    dpi=150
)

plt.close()

# Строим ROC-кривые
plt.figure(figsize=(8, 6))

for version in ["A", "B"]:

    group = df[
        (df["model_version"] == version)
        & (df["status_code"] == 200)
        & df["error"].isna()
    ]

    fpr, tpr, thresholds = roc_curve(
        group["target"],
        group["probability"]
    )

    auc = roc_auc_score(
        group["target"],
        group["probability"]
    )

    plt.plot(
        fpr,
        tpr,
        label=f"Model {version} (AUC={auc:.4f})"
    )

plt.plot(
    [0, 1],
    [0, 1],
    linestyle="--",
    label="Random classifier"
)

plt.title("A/B Testing - ROC Curves")
plt.xlabel("False Positive Rate")
plt.ylabel("True Positive Rate")
plt.legend()
plt.grid(alpha=0.3)
plt.tight_layout()

plt.savefig(
    output_dir / "ab_roc_curves.png",
    dpi=150
)

plt.close()

# Строим матрицы ошибок
fig, axes = plt.subplots(
    1, 2, figsize=(10, 5)
)

for i, version in enumerate(["A", "B"]):

    group = df[
        (df["model_version"] == version)
        & (df["status_code"] == 200)
        & df["error"].isna()
    ]

    matrix = confusion_matrix(
        group["target"],
        group["prediction"],
        labels=[0, 1]
    )

    display = ConfusionMatrixDisplay(
        confusion_matrix=matrix
    )

    display.plot(
        ax=axes[i],
        cmap="Blues",
        colorbar=False
    )

    axes[i].set_title("Model " + version)

plt.tight_layout()

plt.savefig(
    output_dir / "ab_confusion_matrices.png",
    dpi=150
)

plt.close()

# Сравниваем время HTTP-запросов
latency_metrics = [
    "latency_mean_ms",
    "latency_p50_ms",
    "latency_p95_ms",
    "latency_p99_ms"
]

summary.set_index("model_version")[
    latency_metrics
].T.plot(
    kind="bar",
    figsize=(10, 6)
)

plt.title("A/B Testing - HTTP Latency")
plt.ylabel("Latency, ms")
plt.xlabel("")
plt.xticks(
    range(4),
    ["Mean", "P50", "P95", "P99"],
    rotation=0
)

plt.legend(title="Model")
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()

plt.savefig(
    output_dir / "ab_latency.png",
    dpi=150
)

plt.close()

print("\nВсе метрики и графики сохранены")
print("Каталог:", output_dir)