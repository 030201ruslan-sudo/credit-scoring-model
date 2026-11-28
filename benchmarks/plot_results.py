import matplotlib.pyplot as plt
import pandas as pd

# Загружаем результаты экспериментов
df = pd.read_csv("benchmarks/results/summary.csv")

configs = {
    "A": "A: 1 x 250m",
    "B": "B: 1 x 500m",
    "C": "C: 1 x 1000m",
    "D": "D: 2 x 500m"
}

metrics = {
    "rps": "Throughput (requests/sec)",
    "avg_ms": "Average response time (ms)",
    "p95_ms": "p95 response time (ms)",
    "p99_ms": "p99 response time (ms)",
    "cpu_usage_pct": "CPU usage (%)",
    "memory_max_mib": "Memory usage (MiB)",
    "failures": "Failed requests"
}

# Строим графики для каждой метрики
for metric, title in metrics.items():
    plt.figure(figsize=(10, 6))

    for config, label in configs.items():
        data = df[df["config"] == config]

        plt.plot(
            data["users"],
            data[metric],
            marker="o",
            linewidth=2,
            label=label
        )

    plt.title(title)
    plt.xlabel("Number of users")
    plt.ylabel(title)
    plt.xticks([10, 25, 50])
    plt.ylim(bottom=0)
    plt.grid(alpha=0.3)
    plt.legend()

    if metric == "failures":
        plt.yticks([0, 1])

    plt.tight_layout()
    plt.savefig(
        f"benchmarks/results/{metric}.png",
        dpi=150
    )
    plt.close()

    print(f"Saved: benchmarks/results/{metric}.png")

print("\nAll charts created")
