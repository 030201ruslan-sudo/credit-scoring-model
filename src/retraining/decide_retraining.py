
import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

# Получаем каталог запуска
parser = argparse.ArgumentParser()

parser.add_argument("--run-dir", required=True)

args = parser.parse_args()

run_dir = Path(args.run_dir)

# Указываем пути к отчетам
manifest_path = run_dir / "input_manifest.json"

new_data_path = run_dir / "new_data_check.json"

drift_path = (
    run_dir / "monitoring" / "drift_decision.json"
)

# Загружаем информацию о снимках
manifest = json.loads(
    manifest_path.read_text()
)

# Загружаем результат проверки новых данных
new_data = json.loads(
    new_data_path.read_text()
)

new_data_info = manifest["files"]["new_data.csv"]

monitoring_info = manifest["files"]["monitoring_data.csv"]

# Проверяем соответствие отчета снимку
if new_data["available"] != new_data_info["available"]:
    raise ValueError("Некорректный статус новых данных")

if new_data_info["available"] and new_data["data_hash"] != new_data_info["sha256"]:
    raise ValueError("Контрольная сумма данных не совпадает")

new_data_required = new_data["retraining_required"]

if type(new_data_required) is not bool:
    raise ValueError("Некорректный результат проверки данных")

if new_data_required and not new_data_info["available"]:
    raise ValueError("Отсутствуют данные для обучения")

# Проверяем результат мониторинга
drift_required = False

drift_event_id = None

drift_reasons = []

if monitoring_info["available"]:

    drift = json.loads(
        drift_path.read_text()
    )

    if drift["current_data_hash"] != monitoring_info["sha256"]:
        raise ValueError("Отчет дрифта не соответствует снимку")

    drift_required = drift["retraining_required"]

    if type(drift_required) is not bool:
        raise ValueError("Некорректный результат проверки дрифта")

    if drift_required:

        drift_event_id = drift["event_id"]

        drift_reasons = drift["reasons"]

        if not drift_reasons:
            raise ValueError("Не указана причина дрифта")

# Формируем причины переобучения
reasons = []

if new_data_required:
    reasons.append("new_data")

if drift_required:
    reasons.extend(drift_reasons)

# Определяем необходимость переобучения
retraining_required = (
    new_data_required or drift_required
)

# Определяем путь к новым обучающим данным
training_data = None
new_data_hash = None

if new_data_required:

    training_data = new_data_info["path"]

    new_data_hash = new_data_info["sha256"]

# Формируем итоговое решение
decision = {
    "checked_at": datetime.now(UTC).isoformat(),
    "new_data_trigger": new_data_required,
    "drift_trigger": drift_required,
    "retraining_required": retraining_required,
    "reasons": reasons,
    "new_data_path": training_data,
    "new_data_hash": new_data_hash,
    "drift_event_id": drift_event_id
}

# Сохраняем решение
output_path = run_dir / "retraining_decision.json"

output_path.write_text(
    json.dumps(
        decision,
        indent=4,
        ensure_ascii=False
    )
)

print("Триггер новых данных:", new_data_required)
print("Триггер дрифта:", drift_required)
print("Причины переобучения:", reasons)
print("Требуется переобучение:", retraining_required)
print("Решение сохранено:", output_path)
