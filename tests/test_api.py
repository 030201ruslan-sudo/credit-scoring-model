import pytest
from fastapi.testclient import TestClient

from src.api import main

client = TestClient(main.app)


# Устанавливаем тестовый ключ перед каждым тестом
@pytest.fixture(autouse=True)
def configure_api_key(monkeypatch):

    monkeypatch.setattr(main, "API_KEY", "test_api_key")

# Данные клиента
data = {
    "LIMIT_BAL": 20000,
    "SEX": 2,
    "EDUCATION": 2,
    "MARRIAGE": 1,
    "AGE": 24,
    "PAY_0": 2,
    "PAY_2": 2,
    "PAY_3": -1,
    "PAY_4": -1,
    "PAY_5": -2,
    "PAY_6": -2,
    "BILL_AMT1": 3913,
    "BILL_AMT2": 3102,
    "BILL_AMT3": 689,
    "BILL_AMT4": 0,
    "BILL_AMT5": 0,
    "BILL_AMT6": 0,
    "PAY_AMT1": 0,
    "PAY_AMT2": 689,
    "PAY_AMT3": 0,
    "PAY_AMT4": 0,
    "PAY_AMT5": 0,
    "PAY_AMT6": 0
}

headers = {"X-API-Key": "test_api_key"}


# Проверяем работу сервера
def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# Проверяем неправильные данные
def test_invalid_data():
    response = client.post(
        "/predict",
        json={"AGE": 24},
        headers=headers
    )

    assert response.status_code == 422


# Проверяем предсказание модели
def test_predict():
    response = client.post(
        "/predict",
        json=data,
        headers=headers
    )

    assert response.status_code == 200

    result = response.json()

    probability = result["default_probability"]
    prediction = result["default_prediction"]

    assert 0 <= probability <= 1
    assert prediction in [0, 1]
    assert prediction == int(probability >= 0.5)


# Проверяем запрос без ключа
def test_no_api_key():
    response = client.post("/predict", json=data)

    assert response.status_code == 401


# Проверяем неправильный ключ
def test_wrong_api_key():
    response = client.post(
        "/predict",
        json=data,
        headers={"X-API-Key": "wrong_key"}
    )

    assert response.status_code == 401


# Проверяем нулевой кредитный лимит
def test_invalid_limit():
    invalid_data = data.copy()
    invalid_data["LIMIT_BAL"] = 0

    response = client.post(
        "/predict",
        json=invalid_data,
        headers=headers
    )

    assert response.status_code == 422