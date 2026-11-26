import torch
import onnx
from torch import nn

import pandas as pd
import numpy as np
import joblib
import onnxruntime as ort

from src.features.build_features import build_features

# Восстанавливаем архитектуру модели
model = nn.Sequential(
    nn.Linear(31, 64),
    nn.ReLU(),
    nn.Linear(64, 32),
    nn.ReLU(),
    nn.Linear(32, 1)
)

# Загружаем обученные веса
model.load_state_dict(
    torch.load("models/credit_nn.pt", weights_only=True)
)

model.eval()

# Создаем пример входных данных
dummy_input = torch.randn(1, 31)

# Экспортируем модель в ONNX
torch.onnx.export(
    model,
    dummy_input,
    "models/credit_nn.onnx",
    input_names=["input"],
    output_names=["output"],
    dynamic_axes={
        "input": {0: "batch_size"},
        "output": {0: "batch_size"}
    },
    opset_version=18,
    dynamo=False
)

print("Модель экспортирована в ONNX!")

# Проверяем модель ONNX
onnx_model = onnx.load("models/credit_nn.onnx")

onnx.checker.check_model(onnx_model)

print("Проверка ONNX пройдена успешно!")

# Загружаем тестовые данные
test = pd.read_csv("data/processed/test.csv")

X_test = test.drop(columns=["ID", "default.payment.next.month"])

# Подготавливаем признаки
X_test = build_features(X_test)

preprocessor = joblib.load("models/preprocessor.pkl")

X_test = preprocessor.transform(X_test)
X_test = X_test.astype(np.float32)

# Предсказания PyTorch
with torch.no_grad():
    pytorch_predictions = model(torch.tensor(X_test)).numpy()
    
    # Загружаем модель ONNX
session = ort.InferenceSession(
    "models/credit_nn.onnx",
    providers=["CPUExecutionProvider"]
)

# Предсказания ONNX
onnx_predictions = session.run(
    None,
    {"input": X_test}
)[0]

# Сравниваем предсказания
difference = np.abs(pytorch_predictions - onnx_predictions)

print("Максимальная разница:", difference.max())
print("Средняя разница:", difference.mean())

print("Предсказания совпадают:", np.allclose(
    pytorch_predictions,
    onnx_predictions,
    atol=1e-5,
    rtol=1e-5
))