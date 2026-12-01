
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.compose import ColumnTransformer
from sklearn.metrics import (
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from torch import nn

from src.features.build_features import build_features

# Получаем каталог запуска
parser = argparse.ArgumentParser()
parser.add_argument("--run-dir", required=True)
args = parser.parse_args()

run_dir = Path(args.run_dir)

data_dir = run_dir / "data" / "processed"
model_dir = run_dir / "models"

model_dir.mkdir(parents=True, exist_ok=True)

# Фиксируем случайность
torch.manual_seed(42)
np.random.seed(42)

# Ограничиваем количество потоков CPU
torch.set_num_threads(2)

# Загружаем подготовленные данные
train = pd.read_csv(data_dir / "train.csv")
validation = pd.read_csv(data_dir / "validation.csv")

target = "default.payment.next.month"

X_train = train.drop(columns=["ID", target])
y_train = train[target]

X_validation = validation.drop(columns=["ID", target])
y_validation = validation[target]

# Создаем дополнительные признаки
X_train = build_features(X_train)
X_validation = build_features(X_validation)

# Разделяем признаки по типам
categorical_features = ["SEX", "EDUCATION", "MARRIAGE"]

numeric_features = X_train.drop(
    columns=categorical_features
).columns.tolist()

# Настраиваем предобработку
preprocessor = ColumnTransformer([
    ("num", StandardScaler(), numeric_features),
    (
        "cat",
        OneHotEncoder(
            handle_unknown="ignore",
            sparse_output=False
        ),
        categorical_features
    )
])

X_train = preprocessor.fit_transform(X_train)
X_validation = preprocessor.transform(X_validation)

if not np.isfinite(X_train).all():
    raise ValueError("Некорректные обучающие признаки")

if not np.isfinite(X_validation).all():
    raise ValueError("Некорректные валидационные признаки")

input_size = X_train.shape[1]

print("Обучающая выборка:", X_train.shape)
print("Валидационная выборка:", X_validation.shape)
print("Входных признаков:", input_size)

# Преобразуем данные в тензоры
X_train = torch.tensor(X_train, dtype=torch.float32)
X_validation = torch.tensor(X_validation, dtype=torch.float32)

y_train = torch.tensor(
    y_train.values,
    dtype=torch.float32
)

# Создаем нейронную сеть
model = nn.Sequential(
    nn.Linear(input_size, 64),
    nn.ReLU(),
    nn.Linear(64, 32),
    nn.ReLU(),
    nn.Linear(32, 1)
)

criterion = nn.BCEWithLogitsLoss()

optimizer = torch.optim.Adam(
    model.parameters(),
    lr=0.001
)

epochs = 200

# Обучаем модель
model.train()

for epoch in range(epochs):

    optimizer.zero_grad()

    outputs = model(X_train).squeeze(1)

    loss = criterion(outputs, y_train)

    if not torch.isfinite(loss):
        raise ValueError("Некорректное значение Loss")

    loss.backward()

    optimizer.step()

    if (epoch + 1) % 20 == 0:
        print(
            f"Эпоха {epoch + 1}/{epochs}, "
            f"Loss: {loss.item():.4f}"
        )

# Проверяем качество на Validation
model.eval()

with torch.no_grad():

    outputs = model(X_validation).squeeze(1)

    probabilities = torch.sigmoid(outputs).numpy()

    predictions = (probabilities >= 0.5).astype(int)

if not np.isfinite(probabilities).all():
    raise ValueError("Некорректные предсказания")

# Рассчитываем метрики
metrics = {
    "roc_auc": float(
        roc_auc_score(y_validation, probabilities)
    ),
    "precision": float(
        precision_score(
            y_validation,
            predictions,
            zero_division=0
        )
    ),
    "recall": float(
        recall_score(
            y_validation,
            predictions,
            zero_division=0
        )
    ),
    "f1": float(
        f1_score(
            y_validation,
            predictions,
            zero_division=0
        )
    ),
    "train_rows": len(train),
    "validation_rows": len(validation),
    "input_size": input_size,
    "epochs": epochs,
    "learning_rate": 0.001,
    "random_state": 42,
    "final_loss": float(loss.item())
}

# Сохраняем модель-кандидат
torch.save(
    model.state_dict(),
    model_dir / "credit_nn.pt"
)

joblib.dump(
    preprocessor,
    model_dir / "preprocessor.pkl"
)

# Сохраняем результаты обучения
metrics_path = run_dir / "training_metrics.json"

metrics_path.write_text(
    json.dumps(
        metrics,
        indent=4,
        ensure_ascii=False
    )
)

for name, value in metrics.items():
    print(name, ":", value)

print("Модель-кандидат сохранена:", model_dir)
print("Обучение успешно завершено")
