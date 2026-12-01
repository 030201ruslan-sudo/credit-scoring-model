
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import onnx
import onnxruntime as ort
import pandas as pd
import torch
from torch import nn

from src.features.build_features import build_features

# Получаем каталог запуска
parser = argparse.ArgumentParser()
parser.add_argument("--run-dir", required=True)
args = parser.parse_args()

run_dir = Path(args.run_dir)

model_dir = run_dir / "models"
data_dir = run_dir / "data" / "processed"

# Загружаем параметры обучения
metrics = json.loads(
    (run_dir / "training_metrics.json").read_text()
)

input_size = metrics["input_size"]

# Восстанавливаем архитектуру модели
model = nn.Sequential(
    nn.Linear(input_size, 64),
    nn.ReLU(),
    nn.Linear(64, 32),
    nn.ReLU(),
    nn.Linear(32, 1)
)

# Загружаем веса модели-кандидата
model.load_state_dict(
    torch.load(
        model_dir / "credit_nn.pt",
        weights_only=True,
        map_location="cpu"
    )
)

model.eval()

# Экспортируем модель в ONNX
onnx_path = model_dir / "credit_nn.onnx"

dummy_input = torch.zeros(1, input_size)

torch.onnx.export(
    model,
    dummy_input,
    str(onnx_path),
    input_names=["input"],
    output_names=["output"],
    dynamic_axes={
        "input": {0: "batch_size"},
        "output": {0: "batch_size"}
    },
    opset_version=18,
    dynamo=False
)

# Проверяем структуру ONNX
onnx_model = onnx.load(onnx_path)

onnx.checker.check_model(onnx_model)

print("Структура ONNX проверена")

# Загружаем валидационные данные
validation = pd.read_csv(
    data_dir / "validation.csv"
)

target = "default.payment.next.month"

X_validation = validation.drop(
    columns=["ID", target]
)

X_validation = build_features(X_validation)

# Загружаем предобработчик кандидата
preprocessor = joblib.load(
    model_dir / "preprocessor.pkl"
)

X_validation = preprocessor.transform(
    X_validation
).astype(np.float32)

if X_validation.shape[1] != input_size:
    raise ValueError("Количество признаков не совпадает")

if not np.isfinite(X_validation).all():
    raise ValueError("Некорректные входные данные")

# Получаем предсказания PyTorch
with torch.no_grad():

    pytorch_predictions = model(
        torch.tensor(X_validation)
    ).numpy()

# Получаем предсказания ONNX
session = ort.InferenceSession(
    str(onnx_path),
    providers=["CPUExecutionProvider"]
)

onnx_predictions = session.run(
    None,
    {"input": X_validation}
)[0]

# Проверяем размер предсказаний
if pytorch_predictions.shape != onnx_predictions.shape:
    raise ValueError("Размеры предсказаний не совпадают")

if not np.isfinite(pytorch_predictions).all():
    raise ValueError("Некорректные предсказания PyTorch")

if not np.isfinite(onnx_predictions).all():
    raise ValueError("Некорректные предсказания ONNX")

# Сравниваем предсказания
difference = np.abs(
    pytorch_predictions - onnx_predictions
)

predictions_match = bool(
    np.allclose(
        pytorch_predictions,
        onnx_predictions,
        atol=1e-5,
        rtol=1e-5
    )
)

# Проверяем инференс одного наблюдения
single_prediction = session.run(
    None,
    {"input": X_validation[:1]}
)[0]

single_prediction_match = bool(
    np.allclose(
        single_prediction,
        onnx_predictions[:1],
        atol=1e-5,
        rtol=1e-5
    )
)

# Сохраняем результаты проверки
report = {
    "input_size": input_size,
    "validation_rows": len(validation),
    "max_difference": float(difference.max()),
    "mean_difference": float(difference.mean()),
    "predictions_match": predictions_match,
    "single_prediction_match": single_prediction_match,
    "onnx_size_bytes": onnx_path.stat().st_size,
    "opset_version": 18
}

report_path = run_dir / "onnx_validation.json"

report_path.write_text(
    json.dumps(
        report,
        indent=4,
        ensure_ascii=False
    )
)

for name, value in report.items():
    print(name, ":", value)

# Останавливаем пайплайн при ошибке конвертации
if not predictions_match:
    raise ValueError("Предсказания PyTorch и ONNX не совпадают")

if not single_prediction_match:
    raise ValueError("Ошибка одиночного инференса")

print("Конвертация модели-кандидата завершена")
