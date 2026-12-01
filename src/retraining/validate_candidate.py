
import argparse
import json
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

# Получаем каталог запуска
parser = argparse.ArgumentParser()
parser.add_argument("--run-dir", required=True)
args = parser.parse_args()

run_dir = Path(args.run_dir)

# Проверяем результаты конвертации
onnx_report = json.loads(
    (run_dir / "onnx_validation.json").read_text()
)

if not onnx_report["predictions_match"]:
    raise ValueError("Конвертация ONNX не прошла проверку")

if not onnx_report["single_prediction_match"]:
    raise ValueError("Одиночный инференс не прошел проверку")

# Загружаем контрольную выборку
test = pd.read_csv(
    run_dir / "data/processed/test.csv"
)

target = "default.payment.next.month"

X_test = test.drop(columns=["ID", target])
y_test = test[target]

X_test = build_features(X_test)

print("Контрольная выборка:", X_test.shape)

# Указываем каталоги моделей
model_folders = {
    "champion": Path("models"),
    "challenger": run_dir / "models"
}

results = {}

# Проверяем обе модели на одинаковых данных
for name, folder in model_folders.items():

    print("\nПроверяем модель:", name)

    preprocessor = joblib.load(
        folder / "preprocessor.pkl"
    )

    X = preprocessor.transform(X_test)
    X = X.astype(np.float32)

    if not np.isfinite(X).all():
        raise ValueError("Некорректные входные признаки")

    session = ort.InferenceSession(
        str(folder / "credit_nn.onnx"),
        providers=["CPUExecutionProvider"]
    )

    logits = session.run(
        None,
        {"input": X}
    )[0].ravel()

    if len(logits) != len(test):
        raise ValueError("Некорректное количество предсказаний")

    if not np.isfinite(logits).all():
        raise ValueError("Некорректные значения Logit")

    probabilities = expit(logits)

    if not np.isfinite(probabilities).all():
        raise ValueError("Некорректные вероятности")

    if ((probabilities < 0) | (probabilities > 1)).any():
        raise ValueError("Вероятности выходят за границы")

    predictions = (probabilities >= 0.5).astype(int)

    # Рассчитываем метрики
    metrics = {
        "roc_auc": float(
            roc_auc_score(y_test, probabilities)
        ),
        "accuracy": float(
            accuracy_score(y_test, predictions)
        ),
        "precision": float(
            precision_score(
                y_test,
                predictions,
                zero_division=0
            )
        ),
        "recall": float(
            recall_score(
                y_test,
                predictions,
                zero_division=0
            )
        ),
        "f1": float(
            f1_score(
                y_test,
                predictions,
                zero_division=0
            )
        ),
        "log_loss": float(
            log_loss(y_test, probabilities)
        )
    }

    results[name] = metrics

    for metric, value in metrics.items():
        print(metric, ":", round(value, 6))

# Сравниваем качество моделей
champion = results["champion"]
challenger = results["challenger"]

differences = {}

for metric in champion:

    differences[metric] = (
        challenger[metric] - champion[metric]
    )

# Настраиваем пороги качества
thresholds = {
    "min_roc_auc": 0.75,
    "max_roc_auc_drop": 0.01,
    "max_f1_drop": 0.02,
    "max_recall_drop": 0.02
}

# Проверяем критерии допуска
checks = {
    "min_roc_auc": (
        challenger["roc_auc"]
        >= thresholds["min_roc_auc"]
    ),
    "roc_auc_drop": (
        differences["roc_auc"]
        >= -thresholds["max_roc_auc_drop"]
    ),
    "f1_drop": (
        differences["f1"]
        >= -thresholds["max_f1_drop"]
    ),
    "recall_drop": (
        differences["recall"]
        >= -thresholds["max_recall_drop"]
    )
}

accepted = all(checks.values())

# Сохраняем отчет проверки
report = {
    "test_rows": len(test),
    "champion": champion,
    "challenger": challenger,
    "differences": differences,
    "thresholds": thresholds,
    "checks": checks,
    "accepted": accepted
}

report_path = run_dir / "quality_gate.json"

report_path.write_text(
    json.dumps(
        report,
        indent=4,
        ensure_ascii=False
    )
)

# Сохраняем таблицу сравнения
summary = pd.DataFrame(results).T

summary.index.name = "model"

summary.to_csv(
    run_dir / "model_comparison.csv"
)

print("\n=== Сравнение моделей ===")
print(summary.round(6))

print("\n=== Проверка Quality Gate ===")

for name, passed in checks.items():
    print(name, ":", passed)

if accepted:
    print("\nМодель-кандидат допущена к регистрации")
else:
    print("\nМодель-кандидат отклонена")

print("Отчет сохранен:", report_path)
