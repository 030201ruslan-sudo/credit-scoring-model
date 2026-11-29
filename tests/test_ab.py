from unittest.mock import patch

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from prometheus_client import REGISTRY

from src.api import main
from src.models.ab_models import predict_a, predict_b
from src.models.ab_router import get_model_version

# Тестовые данные клиента
payload = {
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
    "PAY_6": 0,
    "BILL_AMT1": 0,
    "BILL_AMT2": 0,
    "BILL_AMT3": 0,
    "BILL_AMT4": 0,
    "BILL_AMT5": 0,
    "BILL_AMT6": 0,
    "PAY_AMT1": 0,
    "PAY_AMT2": 0,
    "PAY_AMT3": 0,
    "PAY_AMT4": 0,
    "PAY_AMT5": 0,
    "PAY_AMT6": 0
}

headers = {"x-api-key": "test-ab-key"}


# Проверяем стабильность распределения
def test_router_stability():

    for client_id in range(1, 101):

        version = get_model_version(client_id)

        assert version in ["A", "B"]
        assert version == get_model_version(client_id)


# Проверяем равномерность распределения
def test_router_distribution():

    versions = []

    for client_id in range(1, 10001):

        versions.append(get_model_version(client_id))

    share_a = versions.count("A") / len(versions)
    share_b = versions.count("B") / len(versions)

    assert 0.47 <= share_a <= 0.53
    assert 0.47 <= share_b <= 0.53


# Проверяем прогнозы обеих моделей
def test_ab_models():

    df = pd.DataFrame([payload])

    for predict in [predict_a, predict_b]:

        predictions, probabilities = predict(df)

        assert len(predictions) == 1
        assert len(probabilities) == 1

        assert predictions[0] in [0, 1]
        assert np.isfinite(probabilities[0])
        assert 0 <= probabilities[0] <= 1

        assert predictions[0] == int(
            probabilities[0] >= 0.5
        )


# Проверяем выбор модели через API
def test_ab_routing(monkeypatch):

    monkeypatch.setattr(main, "API_KEY", "test-ab-key")
    monkeypatch.setenv("METRICS_ENABLED", "false")

    with TestClient(main.app) as client:

        for client_id in [6908, 24576]:

            data = payload.copy()
            data["client_id"] = client_id

            response = client.post(
                "/predict/ab",
                json=data,
                headers=headers
            )

            assert response.status_code == 200

            result = response.json()

            version = get_model_version(client_id)

            assert result["model_version"] == version

            df = pd.DataFrame([payload])

            if version == "A":
                predictions, probabilities = predict_a(df)
            else:
                predictions, probabilities = predict_b(df)

            assert result["default_prediction"] == int(
                predictions[0]
            )

            assert np.isclose(
                result["default_probability"],
                probabilities[0]
            )


# Проверяем повторное обращение клиента
def test_ab_repeated_request(monkeypatch):

    monkeypatch.setattr(main, "API_KEY", "test-ab-key")
    monkeypatch.setenv("METRICS_ENABLED", "false")

    data = payload.copy()
    data["client_id"] = 6908

    with TestClient(main.app) as client:

        first = client.post(
            "/predict/ab",
            json=data,
            headers=headers
        )

        second = client.post(
            "/predict/ab",
            json=data,
            headers=headers
        )

        assert first.status_code == 200
        assert second.status_code == 200

        assert first.json() == second.json()


# Проверяем авторизацию
def test_ab_authentication(monkeypatch):

    monkeypatch.setattr(main, "API_KEY", "test-ab-key")
    monkeypatch.setenv("METRICS_ENABLED", "false")

    data = payload.copy()
    data["client_id"] = 6908

    with TestClient(main.app) as client:

        response = client.post(
            "/predict/ab",
            json=data
        )

        assert response.status_code == 401

        response = client.post(
            "/predict/ab",
            json=data,
            headers={"x-api-key": "wrong-key"}
        )

        assert response.status_code == 401


# Проверяем идентификатор клиента
def test_ab_client_validation(monkeypatch):

    monkeypatch.setattr(main, "API_KEY", "test-ab-key")
    monkeypatch.setenv("METRICS_ENABLED", "false")

    with TestClient(main.app) as client:

        response = client.post(
            "/predict/ab",
            json=payload,
            headers=headers
        )

        assert response.status_code == 422

        for client_id in [0, -1, "invalid"]:

            data = payload.copy()
            data["client_id"] = client_id

            response = client.post(
                "/predict/ab",
                json=data,
                headers=headers
            )

            assert response.status_code == 422


# Проверяем счетчики успешного прогнозирования
def test_ab_metrics(monkeypatch):

    monkeypatch.setattr(main, "API_KEY", "test-ab-key")
    monkeypatch.setenv("METRICS_ENABLED", "false")

    with TestClient(main.app) as client:

        for client_id in [6908, 24576]:

            version = get_model_version(client_id)

            labels = {"model_version": version}

            before = REGISTRY.get_sample_value(
                "ab_requests_total", labels
            )

            duration_before = REGISTRY.get_sample_value(
                "ab_inference_duration_seconds_count",
                labels
            )

            errors_before = REGISTRY.get_sample_value(
                "ab_inference_errors_total",
                labels
            )

            predictions_before = 0

            for prediction in ["0", "1"]:

                predictions_before += REGISTRY.get_sample_value(
                    "ab_predictions_total",
                    {
                        "model_version": version,
                        "prediction": prediction
                    }
                )

            data = payload.copy()
            data["client_id"] = client_id

            response = client.post(
                "/predict/ab",
                json=data,
                headers=headers
            )

            assert response.status_code == 200

            after = REGISTRY.get_sample_value(
                "ab_requests_total", labels
            )

            duration_after = REGISTRY.get_sample_value(
                "ab_inference_duration_seconds_count",
                labels
            )

            errors_after = REGISTRY.get_sample_value(
                "ab_inference_errors_total",
                labels
            )

            predictions_after = 0

            for prediction in ["0", "1"]:

                predictions_after += REGISTRY.get_sample_value(
                    "ab_predictions_total",
                    {
                        "model_version": version,
                        "prediction": prediction
                    }
                )

            assert after - before == 1
            assert duration_after - duration_before == 1
            assert predictions_after - predictions_before == 1
            assert errors_after == errors_before


# Проверяем счетчики при ошибке модели
def test_ab_inference_error(monkeypatch):

    monkeypatch.setattr(main, "API_KEY", "test-ab-key")
    monkeypatch.setenv("METRICS_ENABLED", "false")

    data = payload.copy()
    data["client_id"] = 24576

    assert get_model_version(24576) == "A"

    labels = {"model_version": "A"}

    before = REGISTRY.get_sample_value(
        "ab_inference_errors_total", labels
    )

    with patch(
        "src.api.main.predict_a",
        side_effect=RuntimeError("Test inference error")
    ), TestClient(
        main.app,
        raise_server_exceptions=False
    ) as client:

        response = client.post(
            "/predict/ab",
            json=data,
            headers=headers
        )

        assert response.status_code == 500

    after = REGISTRY.get_sample_value(
        "ab_inference_errors_total", labels
    )

    assert after - before == 1


# Проверяем изоляцию обычных запросов от A/B
def test_ab_metrics_isolation(monkeypatch):

    monkeypatch.setattr(main, "API_KEY", "test-ab-key")
    monkeypatch.setenv("METRICS_ENABLED", "false")

    before = []

    for version in ["A", "B"]:

        before.append(
            REGISTRY.get_sample_value(
                "ab_requests_total",
                {"model_version": version}
            )
        )

    with TestClient(main.app) as client:

        response = client.post(
            "/predict",
            json=payload,
            headers=headers
        )

        assert response.status_code == 200

        assert set(response.json()) == {
            "default_prediction",
            "default_probability"
        }

        data = payload.copy()
        data["client_id"] = 6908

        response = client.post(
            "/predict/ab",
            json=data
        )

        assert response.status_code == 401

    after = []

    for version in ["A", "B"]:

        after.append(
            REGISTRY.get_sample_value(
                "ab_requests_total",
                {"model_version": version}
            )
        )

    assert before == after