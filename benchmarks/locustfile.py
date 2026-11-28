import os

from locust import HttpUser, between, task

API_KEY = os.environ["API_KEY"]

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


# Имитация запросов пользователей
class CreditScoringUser(HttpUser):
    wait_time = between(0.1, 0.5)

    @task
    def predict(self):
        with self.client.post(
            "/predict",
            json=data,
            headers={
                "X-API-Key": API_KEY,
                "Host": "api.staging.scoring.local"
            },
            timeout=10,
            catch_response=True
        ) as response:

            if response.status_code != 200:
                response.failure(f"HTTP status: {response.status_code}")
            else:
                result = response.json()

                probability = result["default_probability"]
                prediction = result["default_prediction"]

                if not 0 <= probability <= 1:
                    response.failure("Invalid probability")
                elif prediction != int(probability >= 0.5):
                    response.failure("Invalid prediction")
                else:
                    response.success()
