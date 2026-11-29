from pathlib import Path

import pandas as pd
from scipy.stats import chi2_contingency, chisquare

output_dir = Path("data/monitoring/ab")

df = pd.read_csv(output_dir / "ab_results.csv")

alpha = 0.05

if not (len(df) == 6000):
    raise ValueError('Не выполнено условие: len(df) == 6000')
if not (df['client_id'].nunique() == 6000):
    raise ValueError("Не выполнено условие: df['client_id'].nunique() == 6000")
if not ((df['status_code'] == 200).all()):
    raise ValueError("Не выполнено условие: (df['status_code'] == 200).all()")
if not (df['error'].isna().all()):
    raise ValueError("Не выполнено условие: df['error'].isna().all()")

# Проверяем распределение клиентов
counts = df["model_version"].value_counts()

observed = [
    counts["A"],
    counts["B"]
]

expected = [
    len(df) / 2,
    len(df) / 2
]

srm_statistic, srm_p_value = chisquare(
    f_obs=observed,
    f_exp=expected
)

srm_detected = srm_p_value < alpha

print("=== Проверка Sample Ratio Mismatch ===")

print("Фактическое распределение:", observed)
print("Ожидаемое распределение:", expected)

print("Chi-square:", round(srm_statistic, 6))
print("p-value:", round(srm_p_value, 6))

if srm_detected:
    print("Обнаружено отклонение от пропорции 50/50")
else:
    print("Статистически значимое отклонение не обнаружено")

# Проверяем распределение целевой переменной
table = pd.crosstab(
    df["model_version"],
    df["target"]
)

statistic, p_value, dof, expected_counts = (
    chi2_contingency(table, correction=False)
)

target_imbalance = p_value < alpha

print("\n=== Проверка баланса целевой переменной ===")

print(table)

print("\nChi-square:", round(statistic, 6))
print("p-value:", round(p_value, 6))
print("Степени свободы:", dof)

if target_imbalance:
    print("Обнаружено различие долей дефолта")
else:
    print("Значимое различие долей дефолта не обнаружено")

# Рассчитываем характеристики групп
groups = []

for version in ["A", "B"]:

    group = df[df["model_version"] == version]

    groups.append({
        "model_version": version,
        "clients": len(group),
        "share": len(group) / len(df),
        "actual_defaults": int(group["target"].sum()),
        "default_rate": group["target"].mean()
    })

group_summary = pd.DataFrame(groups)

print("\n=== Характеристики A/B-групп ===")

print(
    group_summary.round(6).to_string(index=False)
)

# Сохраняем результаты статистических тестов
results = pd.DataFrame([
    {
        "test": "sample_ratio_mismatch",
        "statistic": srm_statistic,
        "p_value": srm_p_value,
        "alpha": alpha,
        "reject_h0": srm_detected
    },
    {
        "test": "target_balance",
        "statistic": statistic,
        "p_value": p_value,
        "alpha": alpha,
        "reject_h0": target_imbalance
    }
])

results.to_csv(
    output_dir / "ab_balance_tests.csv",
    index=False
)

group_summary.to_csv(
    output_dir / "ab_group_balance.csv",
    index=False
)

print("\n=== Итог проверки баланса ===")

print(results.round(6).to_string(index=False))

if not srm_detected and not target_imbalance:

    print("\nПроверки баланса пройдены")

else:

    print("\nОбнаружены различия между группами")

print("Результаты сохранены:", output_dir)