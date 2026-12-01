
import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import onnxruntime as ort
import pandas as pd
from scipy.special import expit
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)

from src.features.build_features import build_features

# Получаем параметры запуска
parser = argparse.ArgumentParser()
parser.add_argument("--current-data", required=True)
parser.add_argument("--output-dir", required=True)

args = parser.parse_args()

current_path = Path(args.current_data)
output_dir = Path(args.output_dir)

reference_path = Path("data/processed/test.csv")

model_path = Path("models/credit_nn.onnx")
preprocessor_path = Path("models/preprocessor.pkl")

target = "default.payment.next.month"

# Загружаем данные
reference = pd.read_csv(reference_path)
current = pd.read_csv(current_path)

# Загружаем рабочую модель
preprocessor = joblib.load(preprocessor_path)

session = ort.InferenceSession(
    str(model_path),
    providers=["CPUExecutionProvider"]
)

results = {}
risk_tables = {}

# Оцениваем модель на двух выборках
for name, data in [
    ("reference", reference),
    ("current", current)
]:

    if len(data) < 100:
        raise ValueError("Недостаточно наблюдений")

    if target not in data.columns:
        raise ValueError("Отсутствует целевая переменная")

    if data.isna().any().any():
        raise ValueError("Обнаружены пропуски")

    y = data[target]

    if set(y.unique()) != {0, 1}:
        raise ValueError("Необходимы оба класса")

    X = data.drop(
        columns=["ID", target],
        errors="ignore"
    )

    expected_columns = reference.drop(
        columns=["ID", target],
        errors="ignore"
    ).columns

    if set(X.columns) != set(expected_columns):
        raise ValueError("Неверный набор признаков")

    X = X[expected_columns]

    X = build_features(X)

    X = preprocessor.transform(X)
    X = X.astype(np.float32)

    if not np.isfinite(X).all():
        raise ValueError("Некорректные признаки")

    # Получаем предсказания
    logits = session.run(
        None,
        {"input": X}
    )[0].ravel()

    if len(logits) != len(data):
        raise ValueError("Неверное количество прогнозов")

    if not np.isfinite(logits).all():
        raise ValueError("Некорректные прогнозы")

    probabilities = expit(logits)

    predictions = (
        probabilities >= 0.5
    ).astype(int)

    # Рассчитываем метрики
    metrics = {
        "roc_auc": float(
            roc_auc_score(y, probabilities)
        ),
        "accuracy": float(
            accuracy_score(y, predictions)
        ),
        "precision": float(
            precision_score(
                y, predictions, zero_division=0
            )
        ),
        "recall": float(
            recall_score(
                y, predictions, zero_division=0
            )
        ),
        "f1": float(
            f1_score(
                y, predictions, zero_division=0
            )
        ),
        "log_loss": float(
            log_loss(y, probabilities)
        )
    }

    results[name] = metrics

    # Разделяем наблюдения по группам риска
    risk_data = pd.DataFrame({
        "target": y.to_numpy(),
        "probability": probabilities
    })

    risk_data["risk_group"] = pd.cut(
        risk_data["probability"],
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
        include_lowest=True
    )

    risk_tables[name] = risk_data.groupby(
        "risk_group",
        observed=False
    )["target"].agg(
        ["count", "mean"]
    )

    print("\nВыборка:", name)

    for metric, value in metrics.items():
        print(metric, ":", round(value, 6))

# Проверяем снижение качества
reference_auc = results["reference"]["roc_auc"]
current_auc = results["current"]["roc_auc"]

auc_drop = reference_auc - current_auc

threshold = 0.05

performance_decay = auc_drop > threshold

# Сравниваем группы риска
risk_comparison = pd.DataFrame({
    "reference_count":
        risk_tables["reference"]["count"],

    "current_count":
        risk_tables["current"]["count"],

    "reference_default_rate":
        risk_tables["reference"]["mean"],

    "current_default_rate":
        risk_tables["current"]["mean"]
})

risk_comparison["default_rate_change"] = (
    risk_comparison["current_default_rate"]
    - risk_comparison["reference_default_rate"]
)

# Учитываем только достаточно большие группы
valid_groups = risk_comparison[
    (risk_comparison["reference_count"] >= 30)
    & (risk_comparison["current_count"] >= 30)
]

changed_groups = int(
    (
        valid_groups["default_rate_change"].abs()
        > 0.10
    ).sum()
)

concept_drift_suspected = (
    performance_decay
    and changed_groups >= 2
)

# Формируем отчет
report = {
    "checked_at": datetime.now(UTC).isoformat(),
    "current_data": str(current_path),

    "current_data_hash": hashlib.sha256(
        current_path.read_bytes()
    ).hexdigest(),

    "reference_data_hash": hashlib.sha256(
        reference_path.read_bytes()
    ).hexdigest(),

    "model_hash": hashlib.sha256(
        model_path.read_bytes()
    ).hexdigest(),

    "preprocessor_hash": hashlib.sha256(
        preprocessor_path.read_bytes()
    ).hexdigest(),

    "reference_rows": len(reference),
    "current_rows": len(current),
    "reference": results["reference"],
    "current": results["current"],
    "roc_auc_drop": auc_drop,
    "threshold": threshold,
    "performance_decay": performance_decay,
    "evaluated_risk_groups": len(valid_groups),
    "changed_risk_groups": changed_groups,
    "concept_drift_suspected": concept_drift_suspected
}

# Сохраняем результаты
output_dir.mkdir(parents=True, exist_ok=True)

(output_dir / "performance.json").write_text(
    json.dumps(
        report,
        indent=4,
        ensure_ascii=False
    )
)

risk_comparison.to_csv(
    output_dir / "risk_groups.csv"
)

print("\n=== Сравнение групп риска ===")
print(risk_comparison.round(4))

print("\nСнижение ROC-AUC:", round(auc_drop, 6))
print("Performance Decay:", performance_decay)
print("Проверено групп риска:", len(valid_groups))
print("Изменившихся групп риска:", changed_groups)
print("Подозрение на Concept Drift:", concept_drift_suspected)

print("Проверка качества модели завершена")
