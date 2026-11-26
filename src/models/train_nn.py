from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.metrics import roc_auc_score, precision_score, recall_score, f1_score

import pandas as pd
import numpy as np
import torch

from torch import nn
from src.features.build_features import build_features

import joblib

# Фиксируем случайность
torch.manual_seed(42)
np.random.seed(42)

# Загружаем подготовленные данные
train = pd.read_csv("data/processed/train.csv")
test = pd.read_csv("data/processed/test.csv")

# Отделяем признаки и целевую переменную
X_train = train.drop(columns=["ID", "default.payment.next.month"])
y_train = train["default.payment.next.month"]

X_test = test.drop(columns=["ID", "default.payment.next.month"])
y_test = test["default.payment.next.month"]

# Добавляем признаки
X_train = build_features(X_train)
X_test = build_features(X_test)

print("Обучающая выборка:", X_train.shape)
print("Тестовая выборка:", X_test.shape)
print(X_train.head())

# Разделяем признаки по типам
categorical_features = ["SEX", "EDUCATION", "MARRIAGE"]

numeric_features = X_train.drop(columns=categorical_features).columns.tolist()

# Создаем предобработку
preprocessor = ColumnTransformer([
    ("num", StandardScaler(), numeric_features),
    ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), categorical_features)
])

# Преобразуем данные
X_train = preprocessor.fit_transform(X_train)
X_test = preprocessor.transform(X_test)

print("Обучающая выборка после предобработки:", X_train.shape)
print("Тестовая выборка после предобработки:", X_test.shape)

# Преобразуем данные в тензоры
X_train = torch.tensor(X_train, dtype=torch.float32)
X_test = torch.tensor(X_test, dtype=torch.float32)

y_train = torch.tensor(y_train.values, dtype=torch.float32)
y_test = torch.tensor(y_test.values, dtype=torch.float32)

# Создаем нейронную сеть
model = nn.Sequential(
    nn.Linear(X_train.shape[1], 64),
    nn.ReLU(),
    nn.Linear(64, 32),
    nn.ReLU(),
    nn.Linear(32, 1)
)

print(model)
# Настраиваем обучение
criterion = nn.BCEWithLogitsLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=0.001)

epochs = 200

# Обучаем нейронную сеть
model.train()

for epoch in range(epochs):

    optimizer.zero_grad()

    outputs = model(X_train).squeeze(1)

    loss = criterion(outputs, y_train)

    loss.backward()

    optimizer.step()

    if (epoch + 1) % 20 == 0:
        print(f"Эпоха {epoch + 1}/{epochs}, Loss: {loss.item():.4f}")

print("Обучение завершено!")

# Переводим модель в режим оценки
model.eval()

# Получаем предсказания
with torch.no_grad():
    outputs = model(X_test).squeeze(1)
    probabilities = torch.sigmoid(outputs)
    predictions = (probabilities >= 0.5).int()

# Преобразуем тензоры в массивы
probabilities = probabilities.numpy()
predictions = predictions.numpy()
y_test = y_test.numpy()

# Рассчитываем метрики
auc = roc_auc_score(y_test, probabilities)
precision = precision_score(y_test, predictions, zero_division=0)
recall = recall_score(y_test, predictions)
f1 = f1_score(y_test, predictions)

print("ROC-AUC:", round(auc, 4))
print("Precision:", round(precision, 4))
print("Recall:", round(recall, 4))
print("F1-score:", round(f1, 4))

# Сохраняем нейронную сеть
torch.save(model.state_dict(), "models/credit_nn.pt")

# Сохраняем предобработку
joblib.dump(preprocessor, "models/preprocessor.pkl")

print("Нейронная сеть сохранена!")
print("Предобработка сохранена!")