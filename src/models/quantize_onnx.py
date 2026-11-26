import os
import onnx

from onnxruntime.quantization import quantize_dynamic, QuantType

import pandas as pd
import numpy as np
import joblib
import onnxruntime as ort

from sklearn.metrics import roc_auc_score, precision_score, recall_score, f1_score
from src.features.build_features import build_features

# Выполняем квантование модели
quantize_dynamic(
    "models/credit_nn.onnx",
    "models/credit_nn_int8.onnx",
    weight_type=QuantType.QInt8
)

# Проверяем оптимизированную модель
onnx_model = onnx.load("models/credit_nn_int8.onnx")
onnx.checker.check_model(onnx_model)

print("Квантование выполнено успешно!")

# Сравниваем размеры моделей
original_size = os.path.getsize("models/credit_nn.onnx")
quantized_size = os.path.getsize("models/credit_nn_int8.onnx")

reduction = (1 - quantized_size / original_size) * 100

print("Исходная модель:", round(original_size / 1024, 2), "КБ")
print("Оптимизированная модель:", round(quantized_size / 1024, 2), "КБ")
print("Уменьшение размера:", round(reduction, 2), "%")

# Загружаем тестовые данные
test = pd.read_csv("data/processed/test.csv")

X_test = test.drop(columns=["ID", "default.payment.next.month"])
y_test = test["default.payment.next.month"]

# Подготавливаем признаки
X_test = build_features(X_test)

preprocessor = joblib.load("models/preprocessor.pkl")

X_test = preprocessor.transform(X_test)
X_test = X_test.astype(np.float32)

# Загружаем оптимизированную модель
session = ort.InferenceSession(
    "models/credit_nn_int8.onnx",
    providers=["CPUExecutionProvider"]
)

# Получаем предсказания
outputs = session.run(None, {"input": X_test})[0]

# Преобразуем логиты в вероятности
probabilities = 1 / (1 + np.exp(-outputs.ravel()))

predictions = (probabilities >= 0.5).astype(int)

# Рассчитываем метрики
auc = roc_auc_score(y_test, probabilities)
precision = precision_score(y_test, predictions, zero_division=0)
recall = recall_score(y_test, predictions)
f1 = f1_score(y_test, predictions)

print("ROC-AUC:", round(auc, 4))
print("Precision:", round(precision, 4))
print("Recall:", round(recall, 4))
print("F1-score:", round(f1, 4))