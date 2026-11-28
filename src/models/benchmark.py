import time

import joblib
import numpy as np
import onnxruntime as ort
import pandas as pd
import torch
from torch import nn

from src.features.build_features import build_features

# Используем один поток для сравнения
torch.set_num_threads(1)

# Загружаем тестовые данные
test = pd.read_csv("data/processed/test.csv")

X_test = test.drop(columns=["ID", "default.payment.next.month"])

X_test = build_features(X_test)

preprocessor = joblib.load("models/preprocessor.pkl")

X_test = preprocessor.transform(X_test)
X_test = X_test.astype(np.float32)

# Загружаем PyTorch
model = nn.Sequential(
    nn.Linear(31, 64),
    nn.ReLU(),
    nn.Linear(64, 32),
    nn.ReLU(),
    nn.Linear(32, 1)
)

model.load_state_dict(
    torch.load("models/credit_nn.pt", weights_only=True)
)

model.eval()

# Настраиваем ONNX Runtime
options = ort.SessionOptions()
options.intra_op_num_threads = 1
options.inter_op_num_threads = 1

# Загружаем ONNX FP32
session_fp32 = ort.InferenceSession(
    "models/credit_nn.onnx",
    sess_options=options,
    providers=["CPUExecutionProvider"]
)

# Загружаем ONNX INT8
session_int8 = ort.InferenceSession(
    "models/credit_nn_int8.onnx",
    sess_options=options,
    providers=["CPUExecutionProvider"]
)

# Подготавливаем одного клиента
sample = X_test[:1]
sample_torch = torch.tensor(sample)

# Прогрев моделей
with torch.no_grad():
    for i in range(100):
        model(sample_torch)
        session_fp32.run(None, {"input": sample})
        session_int8.run(None, {"input": sample})

print("Прогрев моделей завершен!")

# Количество повторений
iterations = 1000

# PyTorch
start = time.perf_counter()

with torch.no_grad():
    for i in range(iterations):
        model(sample_torch)

pytorch_time = (time.perf_counter() - start) / iterations

# ONNX FP32
start = time.perf_counter()

for i in range(iterations):
    session_fp32.run(None, {"input": sample})

fp32_time = (time.perf_counter() - start) / iterations

# ONNX INT8
start = time.perf_counter()

for i in range(iterations):
    session_int8.run(None, {"input": sample})

int8_time = (time.perf_counter() - start) / iterations

# Среднее время предсказания
print("Latency PyTorch:", round(pytorch_time * 1000, 4), "мс")
print("Latency FP32:", round(fp32_time * 1000, 4), "мс")
print("Latency INT8:", round(int8_time * 1000, 4), "мс")

# Пропускная способность
print("Throughput PyTorch:", round(1 / pytorch_time), "объектов/сек")
print("Throughput FP32:", round(1 / fp32_time), "объектов/сек")
print("Throughput INT8:", round(1 / int8_time), "объектов/сек")

# Размеры пакетов
batch_sizes = [32, 128, 1000]
iterations = 100

for batch_size in batch_sizes:

    sample = X_test[:batch_size]
    sample_torch = torch.tensor(sample)

    print("\nРазмер пакета:", batch_size)

    # Прогрев моделей
    with torch.no_grad():
        for i in range(10):
            model(sample_torch)
            session_fp32.run(None, {"input": sample})
            session_int8.run(None, {"input": sample})

    # PyTorch
    start = time.perf_counter()

    with torch.no_grad():
        for i in range(iterations):
            model(sample_torch)

    pytorch_time = (time.perf_counter() - start) / iterations

    # ONNX FP32
    start = time.perf_counter()

    for i in range(iterations):
        session_fp32.run(None, {"input": sample})

    fp32_time = (time.perf_counter() - start) / iterations

    # ONNX INT8
    start = time.perf_counter()

    for i in range(iterations):
        session_int8.run(None, {"input": sample})

    int8_time = (time.perf_counter() - start) / iterations

    # Время обработки пакета
    print("Latency PyTorch:", round(pytorch_time * 1000, 4), "мс")
    print("Latency FP32:", round(fp32_time * 1000, 4), "мс")
    print("Latency INT8:", round(int8_time * 1000, 4), "мс")

    # Пропускная способность
    print("Throughput PyTorch:", round(batch_size / pytorch_time))
    print("Throughput FP32:", round(batch_size / fp32_time))
    print("Throughput INT8:", round(batch_size / int8_time))