
import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

# Получаем каталог запуска
parser = argparse.ArgumentParser()
parser.add_argument("--run-dir", required=True)

args = parser.parse_args()

run_dir = Path(args.run_dir)

incoming_dir = Path("data/retraining/incoming")

snapshot_dir = run_dir / "inputs"

snapshot_dir.mkdir(
    parents=True,
    exist_ok=True
)

# Определяем входящие файлы
files = [
    "new_data.csv",
    "monitoring_data.csv"
]

manifest = {
    "created_at": datetime.now(UTC).isoformat(),
    "files": {}
}

# Создаем снимки входящих данных
for name in files:

    source = incoming_dir / name
    destination = snapshot_dir / name

    if not source.is_file():

        manifest["files"][name] = {
            "available": False
        }

        print(name, "- отсутствует")

        continue

    # Читаем содержимое файла
    content = source.read_bytes()

    if not content:
        raise ValueError("Пустой входящий файл: " + name)

    file_hash = hashlib.sha256(
        content
    ).hexdigest()

    # Сохраняем независимую копию
    with destination.open("xb") as file:
        file.write(content)

    snapshot_hash = hashlib.sha256(
        destination.read_bytes()
    ).hexdigest()

    if file_hash != snapshot_hash:
        raise ValueError("Ошибка создания снимка")

    manifest["files"][name] = {
        "available": True,
        "path": str(destination),
        "sha256": file_hash,
        "size_bytes": len(content)
    }

    print(name, "- снимок создан")
    print("SHA-256:", file_hash)
    print("Размер файла:", len(content))

# Сохраняем информацию о снимках
manifest_path = run_dir / "input_manifest.json"

with manifest_path.open("x") as file:

    json.dump(
        manifest,
        file,
        indent=4,
        ensure_ascii=False
    )

print("\nИнформация о входящих данных сохранена")
print("Каталог снимков:", snapshot_dir)
print("Создание снимков завершено")
