
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_DIR = Path(__file__).resolve().parents[1]


# Запускаем скрипты в изолированном каталоге
def run_script(tmp_path, module, *arguments):

    env = os.environ.copy()

    env["PYTHONPATH"] = str(PROJECT_DIR)

    return subprocess.run(
        [
            sys.executable,
            "-m",
            "src.retraining." + module,
            *arguments
        ],
        check=False,
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=60
    )


# Проверяем отсутствие входящих данных
def test_new_data_missing(tmp_path):

    output = tmp_path / "new_data_check.json"

    result = run_script(
        tmp_path,
        "check_new_data",
        "--new-data",
        "missing.csv",
        "--output",
        str(output)
    )

    assert result.returncode == 0, result.stderr

    report = json.loads(output.read_text())

    assert report["available"] is False

    assert report["retraining_required"] is False


# Проверяем повторное поступление обработанного файла
def test_new_data_already_processed(tmp_path):

    data = tmp_path / "new_data.csv"

    data.write_text("ID,LIMIT_BAL\n1,100000\n")

    data_hash = hashlib.sha256(
        data.read_bytes()
    ).hexdigest()

    registry = tmp_path / "data/retraining/registry"

    registry.mkdir(parents=True)

    state = {
        "processed_data_hashes": [data_hash],
        "processed_drift_events": [],
        "data_batches": [],
        "completed_runs": []
    }

    (registry / "state.json").write_text(
        json.dumps(state)
    )

    output = tmp_path / "new_data_check.json"

    result = run_script(
        tmp_path,
        "check_new_data",
        "--new-data",
        str(data),
        "--output",
        str(output)
    )

    assert result.returncode == 0, result.stderr

    report = json.loads(output.read_text())

    assert report["available"] is True

    assert report["already_processed"] is True

    assert report["retraining_required"] is False

    assert report["data_hash"] == data_hash


# Проверяем создание снимка входящих данных
def test_snapshot_data(tmp_path):

    incoming = tmp_path / "data/retraining/incoming"

    incoming.mkdir(parents=True)

    source = incoming / "new_data.csv"

    source.write_text("ID,LIMIT_BAL\n1,100000\n")

    run_dir = tmp_path / "run"

    result = run_script(
        tmp_path,
        "snapshot_data",
        "--run-dir",
        str(run_dir)
    )

    assert result.returncode == 0, result.stderr

    snapshot = run_dir / "inputs/new_data.csv"

    assert snapshot.is_file()

    assert snapshot.read_bytes() == source.read_bytes()

    assert not (
        run_dir / "inputs/monitoring_data.csv"
    ).exists()

    # Изменяем входящий файл после создания снимка
    source.write_text("ID,LIMIT_BAL\n1,200000\n")

    assert snapshot.read_text() == (
        "ID,LIMIT_BAL\n1,100000\n"
    )


# Проверяем отсутствие файлов при пустом входящем каталоге
def test_snapshot_without_inputs(tmp_path):

    incoming = tmp_path / "data/retraining/incoming"

    incoming.mkdir(parents=True)

    run_dir = tmp_path / "run"

    result = run_script(
        tmp_path,
        "snapshot_data",
        "--run-dir",
        str(run_dir)
    )

    assert result.returncode == 0, result.stderr

    assert not (
        run_dir / "inputs/new_data.csv"
    ).exists()

    assert not (
        run_dir / "inputs/monitoring_data.csv"
    ).exists()


# Проверяем защиту снимка от повторной записи
def test_snapshot_duplicate_run(tmp_path):

    incoming = tmp_path / "data/retraining/incoming"

    incoming.mkdir(parents=True)

    source = incoming / "new_data.csv"

    source.write_text("ID,LIMIT_BAL\n1,100000\n")

    run_dir = tmp_path / "run"

    first = run_script(
        tmp_path,
        "snapshot_data",
        "--run-dir",
        str(run_dir)
    )

    assert first.returncode == 0, first.stderr

    snapshot = run_dir / "inputs/new_data.csv"

    original = snapshot.read_bytes()

    source.write_text("ID,LIMIT_BAL\n1,200000\n")

    second = run_script(
        tmp_path,
        "snapshot_data",
        "--run-dir",
        str(run_dir)
    )

    assert second.returncode != 0

    assert snapshot.read_bytes() == original


# Проверяем защиту накопленных данных
def test_corrupted_batch(tmp_path):

    # Создаем исходные выборки для теста
    processed = tmp_path / "data/processed"

    processed.mkdir(parents=True)

    (processed / "train.csv").write_text(
        "ID,LIMIT_BAL,default.payment.next.month\n"
        "100,100000,0\n"
        "101,200000,1\n"
    )

    (processed / "test.csv").write_text(
        "ID,LIMIT_BAL,default.payment.next.month\n"
        "102,150000,0\n"
        "103,250000,1\n"
    )

    batch = tmp_path / "batch.csv"

    batch.write_text("ID,LIMIT_BAL\n1,100000\n")

    original_hash = hashlib.sha256(
        batch.read_bytes()
    ).hexdigest()

    state = {
        "processed_data_hashes": [original_hash],
        "processed_drift_events": [],
        "data_batches": [
            {
                "path": str(batch),
                "sha256": original_hash,
                "rows": 1
            }
        ],
        "completed_runs": []
    }

    state_path = tmp_path / "state.json"

    state_path.write_text(json.dumps(state))

    original_state = state_path.read_bytes()

    # Изменяем накопленный файл
    batch.write_text("ID,LIMIT_BAL\n1,200000\n")

    run_dir = tmp_path / "run"

    run_dir.mkdir()

    decision = {
        "new_data_trigger": False,
        "drift_trigger": True,
        "retraining_required": True,
        "reasons": ["data_drift"],
        "new_data_path": None,
        "new_data_hash": None,
        "drift_event_id": "test_event"
    }

    (run_dir / "retraining_decision.json").write_text(
        json.dumps(decision)
    )

    result = run_script(
        tmp_path,
        "accumulate_data",
        "--run-dir",
        str(run_dir),
        "--state",
        str(state_path)
    )

    assert result.returncode != 0

    assert "Контрольная сумма файла изменилась" in (
        result.stderr
    )

    assert not (
        run_dir / "accumulated_data.csv"
    ).exists()

    assert state_path.read_bytes() == original_state


# Проверяем защиту от неправильного решения Quality Gate
@pytest.mark.parametrize(
    "accepted,checks,error",
    [
        (
            "true",
            {"min_roc_auc": True},
            "Некорректный результат Quality Gate"
        ),
        (
            True,
            {},
            "Отсутствуют проверки качества"
        ),
        (
            True,
            {"min_roc_auc": False},
            "Результат Quality Gate противоречив"
        ),
        (
            True,
            {"min_roc_auc": 1},
            "Некорректный критерий качества"
        )
    ]
)
def test_invalid_quality_gate(
    tmp_path,
    accepted,
    checks,
    error
):

    run_dir = tmp_path / "run"

    run_dir.mkdir()

    decision = {
        "retraining_required": True
    }

    quality = {
        "accepted": accepted,
        "checks": checks
    }

    (run_dir / "retraining_decision.json").write_text(
        json.dumps(decision)
    )

    (run_dir / "accumulation_report.json").write_text(
        json.dumps({})
    )

    (run_dir / "quality_gate.json").write_text(
        json.dumps(quality)
    )

    state_path = tmp_path / "state.json"

    result = run_script(
        tmp_path,
        "update_state",
        "--run-dir",
        str(run_dir),
        "--state",
        str(state_path)
    )

    assert result.returncode != 0

    assert error in result.stderr

    assert not state_path.exists()


# Проверяем блокировку истории без регистрации модели
def test_missing_registration_report(tmp_path):

    run_dir = tmp_path / "run"

    run_dir.mkdir()

    decision = {
        "retraining_required": True
    }

    quality = {
        "accepted": True,
        "checks": {
            "min_roc_auc": True
        }
    }

    onnx = {
        "predictions_match": True,
        "single_prediction_match": True
    }

    reports = {
        "retraining_decision.json": decision,
        "accumulation_report.json": {},
        "quality_gate.json": quality,
        "training_metrics.json": {},
        "onnx_validation.json": onnx
    }

    for name, report in reports.items():

        (run_dir / name).write_text(
            json.dumps(report)
        )

    models = run_dir / "models"

    models.mkdir()

    for name in [
        "credit_nn.pt",
        "credit_nn.onnx",
        "preprocessor.pkl"
    ]:

        (models / name).write_bytes(b"test")

    (run_dir / "model_comparison.csv").write_text(
        "model,roc_auc\nchallenger,0.8\n"
    )

    state_path = tmp_path / "state.json"

    result = run_script(
        tmp_path,
        "update_state",
        "--run-dir",
        str(run_dir),
        "--state",
        str(state_path)
    )

    assert result.returncode != 0

    assert "Отсутствует отчет регистрации MLflow" in (
        result.stderr
    )

    assert not state_path.exists()
