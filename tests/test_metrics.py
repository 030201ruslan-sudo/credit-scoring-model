import socket
from unittest.mock import patch
from urllib.request import urlopen

from fastapi.testclient import TestClient
from prometheus_client import REGISTRY

from src.api.main import app

client = TestClient(app)

data = {
    "LIMIT_BAL": 160000,
    "SEX": 1,
    "EDUCATION": 1,
    "MARRIAGE": 1,
    "AGE": 35,
    "PAY_0": 0,
    "PAY_2": 0,
    "PAY_3": 0,
    "PAY_4": 0,
    "PAY_5": 0,
    "PAY_6": 0
}

for i in range(1, 7):
    data[f"BILL_AMT{i}"] = 0
    data[f"PAY_AMT{i}"] = 0

headers = {"X-API-Key": "test_api_key"}


# Проверяем счетчик HTTP-запросов
def test_http_requests():

    labels = {
        "method": "GET",
        "endpoint": "/health",
        "status": "200"
    }

    before = REGISTRY.get_sample_value(
        "http_requests_total", labels
    ) or 0

    response = client.get("/health")

    after = REGISTRY.get_sample_value(
        "http_requests_total", labels
    )

    assert response.status_code == 200
    assert after == before + 1

    assert REGISTRY.get_sample_value(
        "http_requests_in_progress"
    ) == 0


# Проверяем измерение HTTP-задержки
def test_http_duration():

    labels = {
        "method": "GET",
        "endpoint": "/health"
    }

    before = REGISTRY.get_sample_value(
        "http_request_duration_seconds_count",
        labels
    ) or 0

    client.get("/health")

    after = REGISTRY.get_sample_value(
        "http_request_duration_seconds_count",
        labels
    )

    assert after == before + 1

    assert REGISTRY.get_sample_value(
        "http_request_duration_seconds_sum",
        labels
    ) > 0


# Проверяем неизвестные маршруты
def test_unknown_endpoint():

    labels = {
        "method": "GET",
        "endpoint": "unknown",
        "status": "404"
    }

    before = REGISTRY.get_sample_value(
        "http_requests_total", labels
    ) or 0

    response = client.get("/test-unknown-route")

    after = REGISTRY.get_sample_value(
        "http_requests_total", labels
    )

    assert response.status_code == 404
    assert after == before + 1


# Проверяем счетчики предсказаний
def test_model_predictions():

    before_0 = REGISTRY.get_sample_value(
        "model_predictions_total",
        {"prediction": "0"}
    )

    before_1 = REGISTRY.get_sample_value(
        "model_predictions_total",
        {"prediction": "1"}
    )

    with patch("src.api.main.API_KEY", "test_api_key"):

        response = client.post(
            "/predict",
            json=data,
            headers=headers
        )

    assert response.status_code == 200

    after_0 = REGISTRY.get_sample_value(
        "model_predictions_total",
        {"prediction": "0"}
    )

    after_1 = REGISTRY.get_sample_value(
        "model_predictions_total",
        {"prediction": "1"}
    )

    prediction = response.json()["default_prediction"]

    assert after_0 == before_0 + int(prediction == 0)
    assert after_1 == before_1 + int(prediction == 1)


# Проверяем время инференса
def test_inference_duration():

    before = REGISTRY.get_sample_value(
        "model_inference_duration_seconds_count"
    )

    with patch("src.api.main.API_KEY", "test_api_key"):

        response = client.post(
            "/predict",
            json=data,
            headers=headers
        )

    after = REGISTRY.get_sample_value(
        "model_inference_duration_seconds_count"
    )

    assert response.status_code == 200
    assert after == before + 1

    assert REGISTRY.get_sample_value(
        "model_inference_duration_seconds_sum"
    ) > 0


# Неверный ключ не должен запускать модель
def test_unauthorized_prediction():

    before = REGISTRY.get_sample_value(
        "model_inference_duration_seconds_count"
    )

    with patch("src.api.main.API_KEY", "test_api_key"):

        response = client.post(
            "/predict",
            json=data,
            headers={"X-API-Key": "wrong_key"}
        )

    after = REGISTRY.get_sample_value(
        "model_inference_duration_seconds_count"
    )

    assert response.status_code == 401
    assert after == before


# Проверяем учет ошибок модели
def test_inference_error():

    before = REGISTRY.get_sample_value(
        "model_inference_errors_total"
    )

    error_client = TestClient(
        app,
        raise_server_exceptions=False
    )

    with (
        patch("src.api.main.API_KEY", "test_api_key"),
        patch("src.api.main.session") as mock_session
    ):

        mock_session.run.side_effect = RuntimeError(
            "Test inference error"
        )

        response = error_client.post(
            "/predict",
            json=data,
            headers=headers
        )

    after = REGISTRY.get_sample_value(
        "model_inference_errors_total"
    )

    assert response.status_code == 500
    assert after == before + 1

    assert REGISTRY.get_sample_value(
        "http_requests_in_progress"
    ) == 0


# Проверяем отдельный сервер метрик
def test_metrics_server(monkeypatch):

    monkeypatch.setenv("METRICS_ENABLED", "true")
    monkeypatch.setenv("METRICS_HOST", "127.0.0.1")

    # ОС автоматически выбирает свободный порт
    monkeypatch.setenv("METRICS_PORT", "0")

    from prometheus_client import start_http_server

    with patch(
        "src.api.main.start_http_server",
        wraps=start_http_server
    ) as mock_server:

        # Сохраняем фактический сервер для проверки
        server_info = []

        def start_server(*args, **kwargs):
            result = start_http_server(*args, **kwargs)
            server_info.append(result)
            return result

        mock_server.side_effect = start_server

        with TestClient(app) as test_client:

            response = test_client.get("/health")
            assert response.status_code == 200

            server, thread = server_info[0]
            port = server.server_address[1]

            url = f"http://127.0.0.1:{port}/metrics"

            with urlopen(url, timeout=5) as response:

                assert response.status == 200
                metrics = response.read().decode()

            assert "http_requests_total" in metrics
            assert "model_predictions_total" in metrics
            assert "model_inference_errors_total" in metrics

            assert test_client.get("/metrics").status_code == 404

        assert not thread.is_alive()

    with socket.socket() as sock:

        sock.settimeout(1)

        assert sock.connect_ex(
            ("127.0.0.1", port)
        ) != 0
