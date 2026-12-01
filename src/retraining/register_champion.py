import hashlib
import json
from pathlib import Path

import mlflow
from mlflow import MlflowClient

# Определяем файлы рабочей модели
models_dir = Path("models")

model_files = [
    "credit_nn.pt",
    "credit_nn.onnx",
    "preprocessor.pkl"
]

# Вычисляем контрольные суммы
hashes = {}

for name in model_files:

    path = models_dir / name

    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError("Отсутствует файл: " + name)

    hashes[name] = hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

# Формируем идентификатор комплекта модели
model_hash = hashlib.sha256(
    (
        hashes["credit_nn.onnx"]
        + hashes["preprocessor.pkl"]
    ).encode()
).hexdigest()

# Получаем метрики рабочей модели
state = json.loads(
    Path(
        "data/retraining/registry/state.json"
    ).read_text()
)

first_run = Path(
    state["completed_runs"][0]["run_dir"]
)

quality = json.loads(
    (first_run / "quality_gate.json").read_text()
)

metrics = quality["champion"]

# Проверяем контрольные суммы модели и препроцессора
performance = json.loads(
    (
        first_run
        / "quality_gate.json"
    ).read_text()
)

if performance["test_rows"] != 6000:
    raise ValueError("Некорректная контрольная выборка")

# Подключаем MLflow
database = Path("mlflow.db").resolve()

tracking_uri = "sqlite:///" + str(database)

mlflow.set_tracking_uri(tracking_uri)
mlflow.set_registry_uri(tracking_uri)

client = MlflowClient()

model_name = "Credit_Scoring_NN"

mlflow.set_experiment(
    "Credit_Scoring_Retraining"
)

# Создаем реестр моделей
registered = client.search_registered_models(
    filter_string=f"name = '{model_name}'"
)

if not registered:

    client.create_registered_model(
        model_name,
        description="Версии модели кредитного скоринга"
    )

# Проверяем существующие версии
versions = client.search_model_versions(
    filter_string=f"name = '{model_name}'"
)

existing_version = None

for version in versions:

    if version.tags.get("model_hash") == model_hash:

        existing_version = version

        break

# Регистрируем исходную модель
if existing_version is None:

    with mlflow.start_run(
        run_name="baseline_champion"
    ) as run:

        mlflow_run_id = run.info.run_id

        mlflow.set_tag("model_role", "champion")

        mlflow.set_tag("model_hash", model_hash)

        mlflow.set_tag("source", "baseline")

        # Сохраняем метрики
        for name, value in metrics.items():

            mlflow.log_metric(
                "champion_" + name,
                value
            )

        # Сохраняем контрольные суммы данных
        for name in ["train", "test"]:

            path = Path(
                f"data/processed/{name}.csv"
            )

            file_hash = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()

            mlflow.log_param(
                name + "_sha256",
                file_hash
            )

        # Сохраняем артефакты модели
        for name in model_files:

            mlflow.log_artifact(
                str(models_dir / name),
                artifact_path="model"
            )

        mlflow.log_dict(
            hashes,
            "model_hashes.json"
        )

        mlflow.log_dict(
            metrics,
            "champion_metrics.json"
        )

        source = run.info.artifact_uri + "/model"

        version = client.create_model_version(
            name=model_name,
            source=source,
            run_id=mlflow_run_id,
            tags={
                "model_hash": model_hash,
                "model_role": "champion",
                "source": "baseline"
            }
        )

        mlflow.set_tag(
            "registered_version",
            str(version.version)
        )

    created = True

else:

    version = existing_version

    created = False

    print("Исходная модель уже зарегистрирована")

if version.status != "READY":
    raise ValueError("Версия модели не готова")

# Назначаем алиас Champion
client.set_registered_model_alias(
    model_name,
    "champion",
    str(version.version)
)

# Сохраняем результат регистрации
report = {
    "model_name": model_name,
    "model_version": version.version,
    "mlflow_run_id": version.run_id,
    "model_hash": model_hash,
    "model_files": hashes,
    "model_role": "champion",
    "version_created": created,
    "metrics": metrics
}

report_path = Path(
    "data/retraining/registry/champion_registration.json"
)

report_path.write_text(
    json.dumps(
        report,
        indent=4,
        ensure_ascii=False
    )
)

print("Регистрация Champion завершена")
print("Название модели:", model_name)
print("Версия:", version.version)
print("Новая версия создана:", created)
print("MLflow Run ID:", version.run_id)
print("ROC-AUC:", metrics["roc_auc"])
print("Алиас: champion")
print("Рабочая модель не изменена")