from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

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

latency_a = df[
    df["model_version"] == "A"
]["latency_ms"].to_numpy()

latency_b = df[
    df["model_version"] == "B"
]["latency_ms"].to_numpy()

if not (len(latency_a) == 3038):
    raise ValueError('Не выполнено условие: len(latency_a) == 3038')
if not (len(latency_b) == 2962):
    raise ValueError('Не выполнено условие: len(latency_b) == 2962')

if not (np.isfinite(latency_a).all()):
    raise ValueError('Не выполнено условие: np.isfinite(latency_a).all()')
if not (np.isfinite(latency_b).all()):
    raise ValueError('Не выполнено условие: np.isfinite(latency_b).all()')

if not ((latency_a > 0).all()):
    raise ValueError('Не выполнено условие: (latency_a > 0).all()')
if not ((latency_b > 0).all()):
    raise ValueError('Не выполнено условие: (latency_b > 0).all()')

alpha = 0.05
n_bootstrap = 5000

rng = np.random.default_rng(42)

# Проверяем различия распределений
statistic, p_value = mannwhitneyu(
    latency_a,
    latency_b,
    alternative="two-sided"
)

print("=== Mann-Whitney U Test ===")

print("U-statistic:", statistic)
print("p-value:", p_value)
print("Уровень значимости:", alpha)

if p_value < alpha:
    print("Обнаружено значимое различие задержек")
else:
    print("Значимое различие задержек не обнаружено")

test_results = pd.DataFrame([{
    "test": "mann_whitney_u",
    "statistic": statistic,
    "p_value": p_value,
    "alpha": alpha,
    "reject_h0": p_value < alpha
}])

test_results.to_csv(
    output_dir / "ab_latency_test.csv",
    index=False
)

# Рассчитываем показатели задержки
def calculate_latency(values):

    return np.array([
        values.mean(),
        np.quantile(values, 0.50),
        np.quantile(values, 0.95),
        np.quantile(values, 0.99)
    ])


metric_names = [
    "latency_mean_ms",
    "latency_p50_ms",
    "latency_p95_ms",
    "latency_p99_ms"
]

original_a = calculate_latency(latency_a)

original_b = calculate_latency(latency_b)

original_difference = original_b - original_a

differences = []

print("\n=== Bootstrap задержек ===")

for i in range(n_bootstrap):

    sample_a = rng.choice(
        latency_a,
        size=len(latency_a),
        replace=True
    )

    sample_b = rng.choice(
        latency_b,
        size=len(latency_b),
        replace=True
    )

    metrics_a = calculate_latency(sample_a)

    metrics_b = calculate_latency(sample_b)

    differences.append(metrics_b - metrics_a)

    if (i + 1) % 1000 == 0:

        print(
            "Выполнено:",
            i + 1,
            "/",
            n_bootstrap,
            flush=True
        )

differences = np.array(differences)

results = []

# Рассчитываем доверительные интервалы
for i, name in enumerate(metric_names):

    lower = np.quantile(differences[:, i], 0.025)

    upper = np.quantile(differences[:, i], 0.975)

    significant = lower > 0 or upper < 0

    winner = "not_significant"

    if upper < 0:
        winner = "B"

    elif lower > 0:
        winner = "A"

    reduction = (
        (original_a[i] - original_b[i])
        / original_a[i] * 100
    )

    results.append({
        "metric": name,
        "model_a": original_a[i],
        "model_b": original_b[i],
        "difference_b_a": original_difference[i],
        "reduction_percent": reduction,
        "ci_lower": lower,
        "ci_upper": upper,
        "significant": significant,
        "winner": winner
    })

summary = pd.DataFrame(results)

summary.to_csv(
    output_dir / "ab_latency_bootstrap.csv",
    index=False
)

pd.DataFrame(
    differences,
    columns=metric_names
).to_csv(
    output_dir / "ab_latency_bootstrap_samples.csv",
    index=False
)

print("\n=== Результаты Bootstrap задержек ===")

print(
    summary.round(6).to_string(index=False)
)

# График доверительных интервалов
plt.figure(figsize=(10, 5))

for i, row in summary.iterrows():

    color = "gray"

    if row["winner"] == "B":
        color = "green"

    elif row["winner"] == "A":
        color = "red"

    plt.hlines(
        y=i,
        xmin=row["ci_lower"],
        xmax=row["ci_upper"],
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
    0,
    color="black",
    linestyle="--",
    label="No difference"
)

plt.yticks(
    range(4),
    ["Mean", "P50", "P95", "P99"]
)

plt.xlabel("Latency difference B - A, ms")

plt.title(
    "A/B Testing - Latency Bootstrap 95% CI"
)

plt.grid(axis="x", alpha=0.3)
plt.legend()
plt.tight_layout()

plt.savefig(
    output_dir / "ab_latency_intervals.png",
    dpi=150
)

plt.close()

# Сравниваем распределения задержек
plt.figure(figsize=(9, 6))

plt.boxplot(
    [latency_a, latency_b],
    tick_labels=["Model A", "Model B"],
    showfliers=True
)

plt.ylabel("HTTP latency, ms")
plt.title("A/B Testing - HTTP Latency Distribution")
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()

plt.savefig(
    output_dir / "ab_latency_distribution.png",
    dpi=150
)

plt.close()

print("\nСтатистический анализ задержек завершен")

print("Результаты и графики сохранены")