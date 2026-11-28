from pathlib import Path

import pandas as pd

results = []

# Собираем результаты всех экспериментов
for config in ["A", "B", "C", "D"]:
    for users in [10, 25, 50]:
        name = f"{config}_{users}"
        folder = Path("reports/loadtest") / name

        # Читаем статистику Locust
        stats = pd.read_csv(folder / "results_stats.csv")
        row = stats[stats["Name"] == "Aggregated"].iloc[0]

        # Собираем данные об использовании ресурсов
        cpu_values = []
        memory_values = []

        cpu = 0
        memory = 0

        for line in (folder / "resources.log").read_text().splitlines():
            if line.startswith("credit-scoring-backend-"):
                parts = line.split()
                cpu += int(parts[1].replace("m", ""))
                memory += int(parts[2].replace("Mi", ""))

            if line.startswith("---"):
                cpu_values.append(cpu)
                memory_values.append(memory)
                cpu = 0
                memory = 0

        # Параметры конфигурации
        replicas = 1
        cpu_limit = 250

        if config == "B":
            cpu_limit = 500
        elif config == "C":
            cpu_limit = 1000
        elif config == "D":
            cpu_limit = 500
            replicas = 2

        total_cpu_limit = cpu_limit * replicas
        total_memory_limit = 512 * replicas

        results.append({
            "experiment": name,
            "config": config,
            "users": users,
            "replicas": replicas,
            "cpu_limit_m": total_cpu_limit,
            "memory_limit_mib": total_memory_limit,
            "requests": int(row["Request Count"]),
            "failures": int(row["Failure Count"]),
            "failure_rate_pct": round(
                row["Failure Count"] / row["Request Count"] * 100, 4
            ),
            "rps": round(row["Requests/s"], 2),
            "avg_ms": round(row["Average Response Time"], 2),
            "p50_ms": row["50%"],
            "p95_ms": row["95%"],
            "p99_ms": row["99%"],
            "max_ms": round(row["Max Response Time"], 2),
            "cpu_max_m": max(cpu_values),
            "memory_max_mib": max(memory_values),
            "cpu_usage_pct": round(
                max(cpu_values) / total_cpu_limit * 100, 2
            ),
            "memory_usage_pct": round(
                max(memory_values) / total_memory_limit * 100, 2
            )
        })

df = pd.DataFrame(results)

# Сохраняем итоговую таблицу
df.to_csv("benchmarks/results/summary.csv", index=False)

print(df.to_string(index=False))
print("\nExperiments:", len(df))
print("Total requests:", df["requests"].sum())
print("Total failures:", df["failures"].sum())
print("\nResults saved to benchmarks/results/summary.csv")
