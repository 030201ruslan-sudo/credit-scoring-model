import os
import secrets

import joblib
import numpy as np
import onnxruntime as ort
import pandas as pd
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from src.features.build_features import build_features

app = FastAPI()

# Получаем ключ из переменной окружения
API_KEY = os.getenv("API_KEY")

# Загружаем модель и предобработчик
preprocessor = joblib.load("models/preprocessor.pkl")

session = ort.InferenceSession(
    "models/credit_nn.onnx",
    providers=["CPUExecutionProvider"]
)


# Данные клиента
class ClientData(BaseModel):
    LIMIT_BAL: float = Field(gt=0)
    SEX: int
    EDUCATION: int
    MARRIAGE: int
    AGE: int

    PAY_0: int
    PAY_2: int
    PAY_3: int
    PAY_4: int
    PAY_5: int
    PAY_6: int

    BILL_AMT1: float
    BILL_AMT2: float
    BILL_AMT3: float
    BILL_AMT4: float
    BILL_AMT5: float
    BILL_AMT6: float

    PAY_AMT1: float
    PAY_AMT2: float
    PAY_AMT3: float
    PAY_AMT4: float
    PAY_AMT5: float
    PAY_AMT6: float


@app.get("/health")
def health():
    return {"status": "ok"}


# Предсказываем дефолт клиента
@app.post("/predict")
def predict(data: ClientData, x_api_key: str = Header(default="")):

    # Проверяем API-ключ
    if not API_KEY:
        raise HTTPException(
            status_code=503,
            detail="API key is not configured"
        )

    if not secrets.compare_digest(
        x_api_key.encode(), API_KEY.encode()
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )

    df = pd.DataFrame([data.model_dump()])

    # Подготавливаем признаки
    df = build_features(df)

    X = preprocessor.transform(df)
    X = X.astype(np.float32)

    # Получаем предсказание ONNX
    outputs = session.run(None, {"input": X})[0]

    # Рассчитываем вероятность дефолта
    probability = float(1 / (1 + np.exp(-outputs[0][0])))

    prediction = int(probability >= 0.5)

    return {
        "default_prediction": prediction,
        "default_probability": probability
    }