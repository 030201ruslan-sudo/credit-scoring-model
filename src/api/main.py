import os
import secrets
import time
from contextlib import asynccontextmanager

import numpy as np
import pandas as pd
from fastapi import FastAPI, Header, HTTPException, Request
from prometheus_client import start_http_server
from pydantic import BaseModel, Field

from src.api.metrics import (
    AB_INFERENCE_DURATION,
    AB_INFERENCE_ERRORS,
    AB_PREDICTIONS,
    AB_REQUESTS,
    HTTP_DURATION,
    HTTP_IN_PROGRESS,
    HTTP_REQUESTS,
    MODEL_INFERENCE_DURATION,
    MODEL_INFERENCE_ERRORS,
    MODEL_PREDICTIONS,
)
from src.features.build_features import build_features
from src.models.ab_models import (
    model_b as session,
)
from src.models.ab_models import (
    predict_a,
    predict_b,
    preprocessor,
)
from src.models.ab_router import get_model_version


# Запускаем отдельный сервер метрик
@asynccontextmanager
async def lifespan(app: FastAPI):

    if os.getenv("METRICS_ENABLED", "false") == "true":

        port = int(os.getenv("METRICS_PORT", "8001"))
        host = os.getenv("METRICS_HOST", "127.0.0.1")

        server, thread = start_http_server(
            port,
            addr=host
        )

        try:
            yield
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    else:
        yield


app = FastAPI(lifespan=lifespan)

# Собираем метрики HTTP-запросов
@app.middleware("http")
async def collect_metrics(request: Request, call_next):

    start = time.perf_counter()
    status = 500

    HTTP_IN_PROGRESS.inc()

    try:
        response = await call_next(request)
        status = response.status_code

        return response

    finally:
        duration = time.perf_counter() - start

        route = request.scope.get("route")
        endpoint = getattr(route, "path", "unknown")

        method = request.method

        if method not in [
            "GET", "POST", "PUT", "PATCH",
            "DELETE", "HEAD", "OPTIONS"
        ]:
            method = "OTHER"

        HTTP_REQUESTS.labels(
            method=method,
            endpoint=endpoint,
            status=str(status)
        ).inc()

        HTTP_DURATION.labels(
            method=method,
            endpoint=endpoint
        ).observe(duration)

        HTTP_IN_PROGRESS.dec()


# Получаем ключ из переменной окружения
API_KEY = os.getenv("API_KEY")

# Модель и предобработчик загружаются в ab_models.py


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
    try:
        with MODEL_INFERENCE_DURATION.time():
            outputs = session.run(None, {"input": X})[0]

    except Exception:
        MODEL_INFERENCE_ERRORS.inc()
        raise

    # Рассчитываем вероятность дефолта
    probability = float(1 / (1 + np.exp(-outputs[0][0])))

    prediction = int(probability >= 0.5)

    MODEL_PREDICTIONS.labels(
        prediction=str(prediction)
    ).inc()

    return {
        "default_prediction": prediction,
        "default_probability": probability
    }


# Данные клиента для A/B-тестирования
class ABClientData(ClientData):
    client_id: int = Field(gt=0)


# Прогноз с выбором версии модели
@app.post("/predict/ab")
def predict_ab(data: ABClientData, x_api_key: str = Header(default="")):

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

    # Определяем версию модели
    version = get_model_version(data.client_id)

    df = pd.DataFrame([
        data.model_dump(exclude={"client_id"})
    ])

    AB_REQUESTS.labels(model_version=version).inc()

    # Получаем прогноз выбранной модели
    try:
        with AB_INFERENCE_DURATION.labels(
            model_version=version
        ).time():

            if version == "A":
                predictions, probabilities = predict_a(df)
            else:
                predictions, probabilities = predict_b(df)

    except Exception:
        AB_INFERENCE_ERRORS.labels(
            model_version=version
        ).inc()

        raise

    AB_PREDICTIONS.labels(
        model_version=version,
        prediction=str(int(predictions[0]))
    ).inc()

    return {
        "default_prediction": int(predictions[0]),
        "default_probability": float(probabilities[0]),
        "model_version": version
    }
