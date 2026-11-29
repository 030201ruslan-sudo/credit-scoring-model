
import joblib
import numpy as np
import onnxruntime as ort

from src.features.build_features import build_features

# Загружаем логистическую регрессию
model_a = joblib.load("models/credit_model.pkl")

# Загружаем предобработчик нейронной сети
preprocessor = joblib.load("models/preprocessor.pkl")

# Загружаем ONNX-модель
model_b = ort.InferenceSession(
    "models/credit_nn.onnx",
    providers=["CPUExecutionProvider"]
)


# Получаем прогноз модели A
def predict_a(df):

    probabilities = model_a.predict_proba(df)[:, 1]

    predictions = (probabilities >= 0.5).astype(int)

    return predictions, probabilities


# Получаем прогноз модели B
def predict_b(df):

    data = build_features(df)

    X = preprocessor.transform(data)

    X = X.astype(np.float32)

    outputs = model_b.run(None, {"input": X})[0]

    probabilities = 1 / (1 + np.exp(-outputs.ravel()))

    predictions = (probabilities >= 0.5).astype(int)

    return predictions, probabilities
