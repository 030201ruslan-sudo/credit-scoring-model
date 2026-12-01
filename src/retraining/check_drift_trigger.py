
import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

# Получаем параметры запуска
parser = argparse.ArgumentParser()

parser.add_argument("--current-data", required=True)
parser.add_argument("--drift-report", required=True)
parser.add_argument("--performance-report", required=True)
parser.add_argument("--output", required=True)

args = parser.parse_args()

current_path = Path(args.current_data)
output_path = Path(args.output)

state_path = Path(
    "data/retraining/registry/state.json"
)

# Загружаем отчеты мониторинга
drift = json.loads(
    Path(args.drift_report).read_text()
)

performance = json.loads(
    Path(args.performance_report).read_text()
)

# Проверяем актуальность отчетов
now = datetime.now(UTC)

max_age_hours = 24

for report in [drift, performance]:

    checked_at = datetime.fromisoformat(
        report["checked_at"]
    )

    age_hours = (
        now - checked_at
    ).total_seconds() / 3600

    if age_hours < 0:
        raise ValueError("Некорректное время отчета")

    if age_hours > max_age_hours:
        raise ValueError("Отчет мониторинга устарел")

    print(
        "Возраст отчета, часов:",
        round(age_hours, 4)
    )

# Проверяем контрольную сумму текущих данных
current_hash = hashlib.sha256(
    current_path.read_bytes()
).hexdigest()

for report in [drift, performance]:

    if report["current_data_hash"] != current_hash:
        raise ValueError(
            "Отчет относится к другому набору данных"
        )

# Проверяем эталонные данные
train_hash = hashlib.sha256(
    Path("data/processed/train.csv").read_bytes()
).hexdigest()

test_hash = hashlib.sha256(
    Path("data/processed/test.csv").read_bytes()
).hexdigest()

if drift["reference_data_hash"] != train_hash:
    raise ValueError("Эталон Data Drift изменился")

if performance["reference_data_hash"] != test_hash:
    raise ValueError("Эталон качества изменился")

# Проверяем рабочую модель
model_hash = hashlib.sha256(
    Path("models/credit_nn.onnx").read_bytes()
).hexdigest()

preprocessor_hash = hashlib.sha256(
    Path("models/preprocessor.pkl").read_bytes()
).hexdigest()

if performance["model_hash"] != model_hash:
    raise ValueError("Рабочая модель изменилась")

if performance["preprocessor_hash"] != preprocessor_hash:
    raise ValueError("Предобработчик изменился")

# Формируем причины переобучения
reasons = []

if drift["data_drift_detected"] is True:
    reasons.append("data_drift")

if performance["performance_decay"] is True:
    reasons.append("performance_decay")

if performance["concept_drift_suspected"] is True:
    reasons.append("concept_drift_suspected")

# Формируем идентификатор события
event_data = (
    current_hash
    + model_hash
    + preprocessor_hash
    + train_hash
    + test_hash
)

event_id = hashlib.sha256(
    event_data.encode()
).hexdigest()

# Загружаем историю обработанных событий
processed_events = []

if state_path.is_file():

    state = json.loads(state_path.read_text())

    processed_events = state.get(
        "processed_drift_events", []
    )

already_processed = event_id in processed_events

# Принимаем решение
retraining_required = (
    bool(reasons)
    and not already_processed
)

decision = {
    "checked_at": now.isoformat(),
    "event_id": event_id,
    "current_data_hash": current_hash,
    "model_hash": model_hash,
    "reasons": reasons,
    "already_processed": already_processed,
    "retraining_required": retraining_required
}

# Сохраняем решение
output_path.parent.mkdir(
    parents=True,
    exist_ok=True
)

output_path.write_text(
    json.dumps(
        decision,
        indent=4,
        ensure_ascii=False
    )
)

print("Идентификатор события:", event_id)
print("Причины переобучения:", reasons)
print("Событие уже обработано:", already_processed)
print("Требуется переобучение:", retraining_required)

print("Решение сохранено:", output_path)
