import argparse
import hashlib
import json
from pathlib import Path

import mlflow
from mlflow import MlflowClient

# Получаем параметры запуска
parser = argparse.ArgumentParser()

parser.add_argument("--run-dir", required=True)

args = parser.parse_args()

run_dir = Path(args.run_dir)

# Загружаем результаты переобучения
quality = json.loads(
    (run_dir / "quality_gate.json").read_text()
)

training = json.loads(
    (run_dir / "training_metrics.json").read_text()
)

onnx = json.loads(
    (run_dir / "onnx_validation.json").read_text()
)

# Проверяем качество кандидата
if quality["accepted"] is not True:
    raise ValueError("Кандидат не прошел Quality Gate")

if not quality["checks"] or not all(quality["checks"].values()):
    raise ValueError("Не все критерии качества пройдены")

if onnx["predictions_match"] is not True:
    raise ValueError("Проверка ONNX не пройдена")

if onnx["single_prediction_match"] is not True:
    raise ValueError("Проверка одиночного прогноза не пройдена")

# Проверяем файлы модели
model_files = [
    "credit_nn.pt",
    "credit_nn.onnx",
    "preprocessor.pkl"
]

hashes = {}

for name in model_files:

    path = run_dir / "models" / name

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

# Подключаем MLflow
database = Path("mlflow.db").resolve()

tracking_uri = "sqlite:///" + str(database)

mlflow.set_tracking_uri(tracking_uri)
mlflow.set_registry_uri(tracking_uri)

client = MlflowClient()

model_name = "Credit_Scoring_NN"

# Создаем эксперимент
experiment = mlflow.set_experiment(
    "Credit_Scoring_Retraining"
)

# Проверяем, регистрировался ли этот запуск ранее
previous_runs = client.search_runs(
    experiment_ids=[experiment.experiment_id],
    filter_string=(
        f"tags.airflow_run_folder = '{run_dir.name}' "
        "AND attributes.status = 'FINISHED'"
    )
)

if len(previous_runs) > 1:
    raise ValueError("Обнаружены повторные Tracking Runs")

if previous_runs:

    previous = previous_runs[0]

    if previous.data.tags.get("model_hash") != model_hash:
        raise ValueError("Модель зарегистрированного запуска изменилась")

    if previous.data.tags.get("quality_gate") != "accepted":
        raise ValueError("Некорректный результат Quality Gate")

    version_number = previous.data.tags.get("registered_version")

    if not version_number:
        raise ValueError("Отсутствует зарегистрированная версия")

    version = client.get_model_version(
        model_name,
        version_number
    )

    if version.status != "READY":
        raise ValueError("Версия модели не готова")

    if version.tags.get("model_hash") != model_hash:
        raise ValueError("Контрольная сумма версии не совпадает")

    report_path = run_dir / "registration_report.json"

    report = {
        "model_name": model_name,
        "model_version": version.version,
        "mlflow_run_id": previous.info.run_id,
        "model_hash": model_hash,
        "model_files": hashes,
        "version_created": (
            previous.data.tags.get("version_created") == "True"
        ),
        "candidate_accepted": True
    }

    if report_path.exists():

        saved_report = json.loads(report_path.read_text())

        if saved_report != report:
            raise ValueError("Отчет регистрации не совпадает")

    else:

        report_path.write_text(
            json.dumps(
                report,
                indent=4,
                ensure_ascii=False
            )
        )

    print("Этот запуск уже зарегистрирован")
    print("Версия:", version.version)
    print("MLflow Run ID:", previous.info.run_id)
    print("Новая версия не создана")
    print("Новый Tracking Run не создан")
    print("Алиасы моделей не изменены")

    raise SystemExit(0)

# Создаем реестр при его отсутствии
registered = client.search_registered_models(
    filter_string=f"name = '{model_name}'"
)

if not registered:

    client.create_registered_model(
        model_name,
        description="Версии модели кредитного скоринга"
    )

# Проверяем наличие идентичной версии
versions = client.search_model_versions(
    filter_string=f"name = '{model_name}'"
)

existing_version = None

for version in versions:

    if version.tags.get("model_hash") == model_hash:

        existing_version = version

        break

# Сохраняем информацию об эксперименте
with mlflow.start_run(
    run_name=run_dir.name
) as run:

    mlflow_run_id = run.info.run_id

    mlflow.set_tag(
        "airflow_run_folder",
        run_dir.name
    )

    mlflow.set_tag("quality_gate", "accepted")

    mlflow.set_tag("model_hash", model_hash)

    # Сохраняем параметры обучения
    for name in [
        "epochs",
        "learning_rate",
        "random_state",
        "input_size",
        "train_rows",
        "validation_rows"
    ]:

        mlflow.log_param(name, training[name])

    # Сохраняем метрики обеих моделей
    for name, value in quality["champion"].items():

        mlflow.log_metric(
            "champion_" + name,
            value
        )

    for name, value in quality["challenger"].items():

        mlflow.log_metric(
            "challenger_" + name,
            value
        )

    # Сохраняем контрольные суммы выборок
    for name in ["train", "validation", "test"]:

        path = (
            run_dir
            / "data/processed"
            / f"{name}.csv"
        )

        file_hash = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

        mlflow.log_param(
            name + "_sha256",
            file_hash
        )

    # Сохраняем контрольные суммы моделей
    mlflow.log_dict(
        hashes,
        "model_hashes.json"
    )

    # Сохраняем отчеты эксперимента
    reports = [
        "training_metrics.json",
        "onnx_validation.json",
        "quality_gate.json",
        "model_comparison.csv",
        "retraining_decision.json",
        "accumulation_report.json"
    ]

    for name in reports:

        mlflow.log_artifact(
            str(run_dir / name),
            artifact_path="reports"
        )

    # Сохраняем причину переобучения
    decision = json.loads(
        (run_dir / "retraining_decision.json").read_text()
    )

    mlflow.set_tag(
        "retraining_reasons",
        ", ".join(decision["reasons"])
    )

    # Регистрируем только уникальную модель
    if existing_version is None:

        for name in model_files:

            mlflow.log_artifact(
                str(run_dir / "models" / name),
                artifact_path="model"
            )

        source = run.info.artifact_uri + "/model"

        version = client.create_model_version(
            name=model_name,
            source=source,
            run_id=mlflow_run_id,
            tags={
                "model_hash": model_hash,
                "quality_gate": "accepted"
            }
        )

        created = True

    else:

        version = existing_version

        created = False

        print("Идентичная версия уже существует")

    if version.status != "READY":
        raise ValueError("Версия модели не готова")

    mlflow.set_tag(
        "registered_version",
        str(version.version)
    )

    mlflow.set_tag(
        "version_created",
        str(created)
    )

# Назначаем алиас кандидата
client.set_registered_model_alias(
    model_name,
    "challenger",
    str(version.version)
)

# Сохраняем результат регистрации
report = {
    "model_name": model_name,
    "model_version": version.version,
    "mlflow_run_id": mlflow_run_id,
    "model_hash": model_hash,
    "model_files": hashes,
    "version_created": created,
    "candidate_accepted": True
}

(run_dir / "registration_report.json").write_text(
    json.dumps(
        report,
        indent=4,
        ensure_ascii=False
    )
)

print("Регистрация кандидата завершена")
print("Название модели:", model_name)
print("Версия:", version.version)
print("Новая версия создана:", created)
print("MLflow Run ID:", mlflow_run_id)
print("Алиас: challenger")
print("Рабочая модель не изменена")