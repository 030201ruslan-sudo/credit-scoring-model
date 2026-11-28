from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

path = Path(__file__).resolve().parent

df = pd.read_csv(path / "results/summary.csv")

# Проверяем результаты
assert len(df) == 20
assert df["iterations"].sum() == 20000
assert not df.isna().any().any()
assert (df["avg_ms"] > 0).all()

df["configuration"] = df["model"] + " " + df["device"]

print("Configurations:", len(df))
print("Measurements:", df["iterations"].sum())

# Сравнение задержки и пропускной способности
metrics = {
    "avg_ms": "Average latency, ms",
    "p50_ms": "P50 latency, ms",
    "p95_ms": "P95 latency, ms",
    "p99_ms": "P99 latency, ms",
    "throughput": "Objects per second"
}

for metric, label in metrics.items():

    table = df.pivot(
        index="batch_size",
        columns="configuration",
        values=metric
    )

    table.plot(
        kind="bar",
        figsize=(12, 6)
    )

    plt.title(label + " - CPU vs GPU")
    plt.xlabel("Batch size")
    plt.ylabel(label)
    plt.xticks(rotation=0)
    plt.grid(axis="y", alpha=0.3)
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        path / "plots" / (metric + ".png"),
        dpi=150
    )

    plt.close()

# Сравниваем обработку одного объекта
single = df[df["batch_size"] == 1]
single = single.sort_values("avg_ms")

plt.figure(figsize=(10, 5))

plt.barh(
    single["configuration"],
    single["avg_ms"]
)

plt.gca().invert_yaxis()
plt.xlabel("Average latency, ms")
plt.title("Single object inference")
plt.grid(axis="x", alpha=0.3)
plt.tight_layout()

plt.savefig(
    path / "plots/batch_1_comparison.png",
    dpi=150
)

plt.close()

print("\n=== Batch 1 comparison ===")

print(
    single[
        ["configuration", "avg_ms", "p95_ms", "throughput"]
    ].round(4).to_string(index=False)
)

print("\n=== Best configuration for each batch ===")

for batch_size in [1, 32, 128, 1000]:

    batch = df[df["batch_size"] == batch_size]
    best = batch.loc[batch["avg_ms"].idxmin()]

    print(
        "Batch:", batch_size,
        "|", best["configuration"],
        "| Avg ms:", round(best["avg_ms"], 4)
    )

print("\nPlots saved successfully")
