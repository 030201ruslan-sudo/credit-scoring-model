
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

import pytest

PROJECT_DIR = Path(__file__).resolve().parents[2]

DAG_PATH = (
    PROJECT_DIR
    / "airflow/dags/credit_scoring_retraining.py"
)

# Загружаем модуль DAG
spec = importlib.util.spec_from_file_location(
    "retraining_dag",
    DAG_PATH
)

module = importlib.util.module_from_spec(spec)

spec.loader.exec_module(module)

dag = module.dag


# Проверяем импорт DAG
def test_dag_import():

    assert dag.dag_id == "credit_scoring_retraining"

    assert len(dag.tasks) == 16


# Проверяем наличие всех задач
def test_dag_tasks():

    expected = {
        "snapshot_data",
        "check_new_data",
        "check_monitoring",
        "decide_retraining",
        "retraining_branch",
        "skip_retraining",
        "accumulate_data",
        "prepare_data",
        "train_candidate",
        "export_candidate",
        "validate_candidate",
        "quality_gate",
        "candidate_accepted",
        "candidate_rejected",
        "register_candidate",
        "update_state"
    }

    assert set(dag.task_ids) == expected


# Проверяем расписание
def test_dag_schedule():

    tree = ast.parse(DAG_PATH.read_text())

    schedules = []

    for node in ast.walk(tree):

        if isinstance(node, ast.keyword) and node.arg == "schedule":

            schedules.append(
                ast.literal_eval(node.value)
            )

    assert schedules == ["0 3 * * *"]

    assert str(dag.timezone) == "UTC"

    assert dag.catchup is False


# Проверяем ограничения параллельных запусков
def test_dag_execution_limits():

    assert dag.max_active_runs == 1

    assert dag.max_active_tasks == 1

    assert dag.default_args["retries"] == 0

    assert (
        dag.default_args["execution_timeout"]
        .total_seconds()
        == 600
    )


# Проверяем последовательность задач
def test_dag_dependencies():

    dependencies = {
        "snapshot_data": {
            "check_new_data",
            "check_monitoring"
        },
        "check_new_data": {"decide_retraining"},
        "check_monitoring": {"decide_retraining"},
        "decide_retraining": {"retraining_branch"},
        "retraining_branch": {
            "accumulate_data",
            "skip_retraining"
        },
        "skip_retraining": set(),
        "accumulate_data": {"prepare_data"},
        "prepare_data": {"train_candidate"},
        "train_candidate": {"export_candidate"},
        "export_candidate": {"validate_candidate"},
        "validate_candidate": {"quality_gate"},
        "quality_gate": {
            "candidate_accepted",
            "candidate_rejected"
        },
        "candidate_accepted": {"register_candidate"},
        "candidate_rejected": {"update_state"},
        "register_candidate": {"update_state"},
        "update_state": set()
    }

    for name, expected in dependencies.items():

        current = dag.get_task(name)

        assert current.downstream_task_ids == expected


# Проверяем условие обновления истории
def test_update_state_trigger_rule():

    current = dag.get_task("update_state")

    assert current.upstream_task_ids == {
        "register_candidate",
        "candidate_rejected"
    }

    assert current.trigger_rule == (
        "none_failed_min_one_success"
    )


# Проверяем безопасное имя каталога
def test_run_folder():

    run_id = "manual__test_retraining"

    expected = hashlib.sha256(
        run_id.encode()
    ).hexdigest()

    actual = module.get_run_folder(run_id)

    assert actual == expected

    assert len(actual) == 64

    assert module.get_run_folder(
        "manual__another_run"
    ) != actual


# Проверяем решение о переобучении
@pytest.mark.parametrize(
    "required,expected",
    [
        (True, "accumulate_data"),
        (False, "skip_retraining")
    ]
)
def test_retraining_branch(
    tmp_path,
    required,
    expected
):

    run_id = "manual__test_retraining"

    folder = (
        tmp_path
        / "data/retraining/runs"
        / module.get_run_folder(run_id)
    )

    folder.mkdir(parents=True)

    report = {
        "retraining_required": required,
        "reasons": []
    }

    (folder / "retraining_decision.json").write_text(
        json.dumps(report)
    )

    current = dag.get_task("retraining_branch")

    with (
        patch.object(
            module,
            "project_dir",
            tmp_path
        ),
        patch.object(
            module,
            "get_current_context",
            return_value={"run_id": run_id}
        )
    ):

        actual = current.python_callable()

    assert actual == expected


# Проверяем обе ветки Quality Gate
@pytest.mark.parametrize(
    "accepted,expected",
    [
        (True, "candidate_accepted"),
        (False, "candidate_rejected")
    ]
)
def test_quality_gate(
    tmp_path,
    accepted,
    expected
):

    run_id = "manual__test_quality"

    folder = (
        tmp_path
        / "data/retraining/runs"
        / module.get_run_folder(run_id)
    )

    folder.mkdir(parents=True)

    report = {
        "accepted": accepted,
        "checks": {
            "min_roc_auc": accepted
        }
    }

    (folder / "quality_gate.json").write_text(
        json.dumps(report)
    )

    current = dag.get_task("quality_gate")

    with (
        patch.object(
            module,
            "project_dir",
            tmp_path
        ),
        patch.object(
            module,
            "get_current_context",
            return_value={"run_id": run_id}
        )
    ):

        actual = current.python_callable()

    assert actual == expected


# Проверяем некорректные решения ветвления
@pytest.mark.parametrize(
    "task_id,filename,report",
    [
        (
            "retraining_branch",
            "retraining_decision.json",
            {
                "retraining_required": "true",
                "reasons": []
            }
        ),
        (
            "quality_gate",
            "quality_gate.json",
            {
                "accepted": "true",
                "checks": {}
            }
        )
    ]
)
def test_invalid_branch_decision(
    tmp_path,
    task_id,
    filename,
    report
):

    run_id = "manual__invalid_decision"

    folder = (
        tmp_path
        / "data/retraining/runs"
        / module.get_run_folder(run_id)
    )

    folder.mkdir(parents=True)

    (folder / filename).write_text(
        json.dumps(report)
    )

    current = dag.get_task(task_id)

    with (
        patch.object(
            module,
            "project_dir",
            tmp_path
        ),
        patch.object(
            module,
            "get_current_context",
            return_value={"run_id": run_id}
        ),
        pytest.raises(ValueError)
    ):

        current.python_callable()
