
from pathlib import Path

import joblib
import numpy as np
import onnxruntime as ort
import pandas as pd

from src.features.build_features import build_features

# Загружаем модель и предобработчик
preprocessor = joblib.load("models/preprocessor.pkl")

session = ort.InferenceSession(
    "models/credit_nn.onnx",
    providers=["CPUExecutionProvider"]
)

target = "default.payment.next.month"

datasets = [
    "reference",
    "current_normal",
    "current_data_drift",
    "current_concept_drift"
]

folder = Path("data/monitoring/predictions")
folder.mkdir(parents=True, exist_ok=True)

results = []

# Получаем прогнозы для каждой выборки
for name in datasets:

    data = pd.read_csv(f"data/monitoring/{name}.csv")

    X = data.drop(columns=[target])

    X = build_features(X)

    X = preprocessor.transform(X)
    X = X.astype(np.float32)

    if not (np.isfinite(X).all()):
        raise ValueError('Не выполнено условие: np.isfinite(X).all()')

    # Получаем прогноз модели
    outputs = session.run(
        None,
        {"input": X}
    )[0]

    logits = outputs.ravel()

    if not (np.isfinite(logits).all()):
        raise ValueError('Не выполнено условие: np.isfinite(logits).all()')

    probabilities = 1 / (1 + np.exp(-logits))

    predictions = (probabilities >= 0.5).astype(int)

    if not (len(predictions) == len(data)):
        raise ValueError('Не выполнено условие: len(predictions) == len(data)')
    if not (np.isfinite(probabilities).all()):
        raise ValueError('Не выполнено условие: np.isfinite(probabilities).all()')

    # Сохраняем прогнозы и целевые значения
    result = pd.DataFrame({
        "target": data[target],
        "prediction": predictions,
        "probability": probabilities
    })

    result.to_csv(
        folder / f"{name}.csv",
        index=False
    )

    results.append({
        "dataset": name,
        "clients": len(data),
        "actual_default_rate": data[target].mean(),
        "predicted_default_rate": predictions.mean(),
        "mean_probability": probabilities.mean()
    })

    print("\nВыборка:", name)
    print("Количество прогнозов:", len(predictions))
    print("Средняя вероятность:", round(probabilities.mean(), 4))
    print("Предсказано дефолтов:", predictions.sum())
    print("Фактических дефолтов:", data[target].sum())

# Сохраняем общую статистику
summary = pd.DataFrame(results)

summary.to_csv(
    folder / "prediction_summary.csv",
    index=False
)

print("\nРезультаты прогнозирования:")
print(summary.round(4).to_string(index=False))

print("\nПрогнозы сохранены")
