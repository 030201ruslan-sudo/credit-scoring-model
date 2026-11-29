from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)

output_dir = Path("data/monitoring/ab")

df = pd.read_csv(output_dir / "ab_results.csv")

if not (len(df) == 6000):
    raise ValueError('Не выполнено условие: len(df) == 6000')
if not (df['client_id'].nunique() == 6000):
    raise ValueError("Не выполнено условие: df['client_id'].nunique() == 6000")
if not ((df['status_code'] == 200).all()):
    raise ValueError("Не выполнено условие: (df['status_code'] == 200).all()")
if not (df['error'].isna().all()):
    raise ValueError("Не выполнено условие: df['error'].isna().all()")

group_a = df[df["model_version"] == "A"]
group_b = df[df["model_version"] == "B"]

if not (len(group_a) == 3038):
    raise ValueError('Не выполнено условие: len(group_a) == 3038')
if not (len(group_b) == 2962):
    raise ValueError('Не выполнено условие: len(group_b) == 2962')

# Подготавливаем данные
y_a = group_a["target"].to_numpy()
pred_a = group_a["prediction"].to_numpy()
prob_a = group_a["probability"].to_numpy()

y_b = group_b["target"].to_numpy()
pred_b = group_b["prediction"].to_numpy()
prob_b = group_b["probability"].to_numpy()

n_bootstrap = 5000
alpha = 0.05

rng = np.random.default_rng(42)

metric_names = [
    "roc_auc",
    "accuracy",
    "precision",
    "recall",
    "f1",
    "log_loss"
]

# Рассчитываем метрики
def calculate_metrics(y, predictions, probabilities):

    return np.array([
        roc_auc_score(y, probabilities),
        accuracy_score(y, predictions),
        precision_score(y, predictions, zero_division=0),
        recall_score(y, predictions, zero_division=0),
        f1_score(y, predictions, zero_division=0),
        log_loss(y, probabilities, labels=[0, 1])
    ])


original_a = calculate_metrics(y_a, pred_a, prob_a)

original_b = calculate_metrics(y_b, pred_b, prob_b)

original_difference = original_b - original_a

bootstrap_a = []
bootstrap_b = []

print("=== Запускаем Bootstrap ===")

print("Количество повторений:", n_bootstrap)

for i in range(n_bootstrap):

    # Выборки с возвращением
    index_a = rng.integers(0, len(y_a), size=len(y_a))

    index_b = rng.integers(0, len(y_b), size=len(y_b))

    metrics_a = calculate_metrics(
        y_a[index_a],
        pred_a[index_a],
        prob_a[index_a]
    )

    metrics_b = calculate_metrics(
        y_b[index_b],
        pred_b[index_b],
        prob_b[index_b]
    )

    bootstrap_a.append(metrics_a)
    bootstrap_b.append(metrics_b)

    if (i + 1) % 500 == 0:

        print(
            "Выполнено:",
            i + 1,
            "/",
            n_bootstrap,
            flush=True
        )

bootstrap_a = np.array(bootstrap_a)

bootstrap_b = np.array(bootstrap_b)

differences = bootstrap_b - bootstrap_a

results = []

# Рассчитываем доверительные интервалы
for i, name in enumerate(metric_names):

    lower_a = np.quantile(bootstrap_a[:, i], alpha / 2)

    upper_a = np.quantile(
        bootstrap_a[:, i],
        1 - alpha / 2
    )

    lower_b = np.quantile(bootstrap_b[:, i], alpha / 2)

    upper_b = np.quantile(
        bootstrap_b[:, i],
        1 - alpha / 2
    )

    lower = np.quantile(differences[:, i], alpha / 2)

    upper = np.quantile(
        differences[:, i],
        1 - alpha / 2
    )

    significant = lower > 0 or upper < 0

    winner = "not_significant"

    if significant:

        if name == "log_loss":

            if upper < 0:
                winner = "B"
            else:
                winner = "A"

        else:

            if lower > 0:
                winner = "B"
            else:
                winner = "A"

    results.append({
        "metric": name,
        "model_a": original_a[i],
        "model_b": original_b[i],
        "ci_a_lower": lower_a,
        "ci_a_upper": upper_a,
        "ci_b_lower": lower_b,
        "ci_b_upper": upper_b,
        "difference_b_a": original_difference[i],
        "ci_difference_lower": lower,
        "ci_difference_upper": upper,
        "significant": significant,
        "winner": winner
    })

    print("\nМетрика:", name)

    print("Модель A:", round(original_a[i], 6))

    print("Модель B:", round(original_b[i], 6))

    print("Разница B - A:", round(original_difference[i], 6))

    print(
        "95% CI:",
        round(lower, 6),
        round(upper, 6)
    )

    print("Значимое различие:", significant)

    print("Предпочтительная модель:", winner)

# Сохраняем результаты
summary = pd.DataFrame(results)

summary.to_csv(
    output_dir / "ab_bootstrap_summary.csv",
    index=False
)

pd.DataFrame(
    differences,
    columns=metric_names
).to_csv(
    output_dir / "ab_bootstrap_samples.csv",
    index=False
)

# График доверительных интервалов
plt.figure(figsize=(10, 6))

for i, row in summary.iterrows():

    color = "gray"

    if row["winner"] == "B":
        color = "green"

    elif row["winner"] == "A":
        color = "red"

    plt.hlines(
        y=i,
        xmin=row["ci_difference_lower"],
        xmax=row["ci_difference_upper"],
        color=color,
        linewidth=2
    )

    plt.scatter(
        row["difference_b_a"],
        i,
        color=color,
        s=50
    )

plt.axvline(
    x=0,
    color="black",
    linestyle="--",
    label="No difference"
)

plt.yticks(
    range(len(metric_names)),
    metric_names
)

plt.xlabel("Difference B - A")
plt.title("A/B Testing - 95% Bootstrap Confidence Intervals")
plt.grid(axis="x", alpha=0.3)
plt.legend()
plt.tight_layout()

plt.savefig(
    output_dir / "ab_bootstrap_intervals.png",
    dpi=150
)

plt.close()

# Распределение разницы ROC-AUC
plt.figure(figsize=(9, 5))

plt.hist(
    differences[:, 0],
    bins=40,
    edgecolor="black",
    alpha=0.7
)

plt.axvline(
    x=0,
    color="black",
    linestyle="--",
    label="No difference"
)

plt.axvline(
    x=summary.iloc[0]["ci_difference_lower"],
    color="red",
    linestyle="--",
    label="95% CI"
)

plt.axvline(
    x=summary.iloc[0]["ci_difference_upper"],
    color="red",
    linestyle="--"
)

plt.axvline(
    x=original_difference[0],
    color="green",
    label="Observed difference"
)

plt.title("Bootstrap Distribution - ROC-AUC Difference")
plt.xlabel("ROC-AUC Difference B - A")
plt.ylabel("Frequency")
plt.legend()
plt.tight_layout()

plt.savefig(
    output_dir / "ab_bootstrap_roc_auc.png",
    dpi=150
)

plt.close()

print("\n=== Итоговые результаты Bootstrap ===")

columns = [
    "metric",
    "difference_b_a",
    "ci_difference_lower",
    "ci_difference_upper",
    "significant",
    "winner"
]

print(
    summary[columns].round(6).to_string(index=False)
)

print("\nРезультаты и графики сохранены")