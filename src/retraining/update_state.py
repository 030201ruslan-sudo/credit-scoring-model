
import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

# Получаем параметры запуска
parser = argparse.ArgumentParser()

parser.add_argument("--run-dir", required=True)

parser.add_argument(
    "--state",
    default="data/retraining/registry/state.json"
)

args = parser.parse_args()

run_dir = Path(args.run_dir)
state_path = Path(args.state)

# Загружаем результаты переобучения
decision = json.loads(
    (run_dir / "retraining_decision.json").read_text()
)

accumulation = json.loads(
    (run_dir / "accumulation_report.json").read_text()
)

quality = json.loads(
    (run_dir / "quality_gate.json").read_text()
)

# Проверяем завершение цикла
if decision["retraining_required"] is not True:
    raise ValueError("Переобучение не выполнялось")

if type(quality["accepted"]) is not bool:
    raise ValueError("Некорректный результат Quality Gate")

checks = quality["checks"]

if not checks:
    raise ValueError("Отсутствуют проверки качества")

for passed in checks.values():

    if type(passed) is not bool:
        raise ValueError("Некорректный критерий качества")

if quality["accepted"] != all(checks.values()):
    raise ValueError("Результат Quality Gate противоречив")

# Проверяем наличие результатов обучения
required_files = [
    "models/credit_nn.pt",
    "models/credit_nn.onnx",
    "models/preprocessor.pkl",
    "training_metrics.json",
    "onnx_validation.json",
    "model_comparison.csv"
]

for name in required_files:

    path = run_dir / name

    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError("Отсутствует результат: " + name)

# Проверяем экспорт ONNX
onnx_report = json.loads(
    (run_dir / "onnx_validation.json").read_text()
)

if onnx_report["predictions_match"] is not True:
    raise ValueError("Проверка ONNX не пройдена")

if onnx_report["single_prediction_match"] is not True:
    raise ValueError("Проверка одиночного прогноза не пройдена")

# Проверяем регистрацию качественного кандидата
registration = None

if quality["accepted"]:

    registration_path = run_dir / "registration_report.json"

    if not registration_path.is_file():
        raise ValueError("Отсутствует отчет регистрации MLflow")

    registration = json.loads(
        registration_path.read_text()
    )

    if registration["candidate_accepted"] is not True:
        raise ValueError("Некорректный результат регистрации")

    if registration["model_name"] != "Credit_Scoring_NN":
        raise ValueError("Некорректное название модели")

    if not registration["mlflow_run_id"]:
        raise ValueError("Отсутствует MLflow Run ID")

    if int(registration["model_version"]) < 1:
        raise ValueError("Некорректная версия модели")

    # Проверяем контрольные суммы зарегистрированных файлов
    hashes = {}

    for name in [
        "credit_nn.pt",
        "credit_nn.onnx",
        "preprocessor.pkl"
    ]:

        path = run_dir / "models" / name

        hashes[name] = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

    if registration["model_files"] != hashes:
        raise ValueError("Файлы зарегистрированной модели изменились")

    model_hash = hashlib.sha256(
        (
            hashes["credit_nn.onnx"]
            + hashes["preprocessor.pkl"]
        ).encode()
    ).hexdigest()

    if registration["model_hash"] != model_hash:
        raise ValueError("Контрольная сумма модели не совпадает")

# Загружаем существующую историю
state = {
    "processed_data_hashes": [],
    "processed_drift_events": [],
    "data_batches": [],
    "completed_runs": []
}

if state_path.is_file():

    state.update(
        json.loads(state_path.read_text())
    )

run_id = run_dir.resolve().name

# Защищаем историю от повторного обновления
for run in state["completed_runs"]:

    if run["run_id"] == run_id:

        print("Запуск уже зарегистрирован")

        raise SystemExit(0)

# Проверяем сохранность накопленных файлов
batches = accumulation["batches"]

batch_hashes = []

for batch in batches:

    path = Path(batch["path"])

    file_hash = hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

    if file_hash != batch["sha256"]:
        raise ValueError("Накопленный файл изменился")

    if file_hash in batch_hashes:
        raise ValueError("Повторяющийся набор данных")

    batch_hashes.append(file_hash)

# Проверяем сохранность предыдущих наборов
for batch in state["data_batches"]:

    if batch not in batches:
        raise ValueError("Потерян предыдущий набор данных")

# Регистрируем новые данные
if decision["new_data_trigger"]:

    data_hash = decision["new_data_hash"]

    if data_hash not in batch_hashes:
        raise ValueError("Новый набор отсутствует")

    if data_hash in state["processed_data_hashes"]:
        raise ValueError("Набор уже зарегистрирован")

    state["processed_data_hashes"].append(
        data_hash
    )

# Регистрируем событие дрифта
if decision["drift_trigger"]:

    event_id = decision["drift_event_id"]

    if not event_id:
        raise ValueError("Отсутствует идентификатор события")

    if event_id in state["processed_drift_events"]:
        raise ValueError("Событие уже зарегистрировано")

    state["processed_drift_events"].append(
        event_id
    )

# Сохраняем накопленные наборы
state["data_batches"] = batches

# Сохраняем историю запуска
state["completed_runs"].append({
    "run_id": run_id,
    "completed_at": datetime.now(UTC).isoformat(),
    "run_dir": str(run_dir),
    "reasons": decision["reasons"],
    "accumulated_rows": accumulation["rows"],
    "candidate_accepted": quality["accepted"],
    "model_version": (
        registration["model_version"]
        if registration is not None
        else None
    ),
    "mlflow_run_id": (
        registration["mlflow_run_id"]
        if registration is not None
        else None
    )
})

state["updated_at"] = datetime.now(UTC).isoformat()

# Атомарно обновляем историю
state_path.parent.mkdir(
    parents=True,
    exist_ok=True
)

temporary_path = state_path.with_suffix(".tmp")

temporary_path.write_text(
    json.dumps(
        state,
        indent=4,
        ensure_ascii=False
    )
)

temporary_path.replace(state_path)

print("История обработки обновлена")
print("Обработанных наборов:", len(state["processed_data_hashes"]))
print("Обработанных событий:", len(state["processed_drift_events"]))
print("Завершенных запусков:", len(state["completed_runs"]))
print("Накоплено наблюдений:", accumulation["rows"])
print("Кандидат допущен:", quality["accepted"])
print("История сохранена:", state_path)
