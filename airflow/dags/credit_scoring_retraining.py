import hashlib
import json
import shlex
from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.providers.standard.operators.empty import EmptyOperator
from airflow.sdk import DAG, get_current_context, task

# Определяем пути проекта
project_dir = Path(__file__).resolve().parents[2]

python_path = shlex.quote(
    str(project_dir / ".venv/bin/python")
)

monitoring_python = shlex.quote(
    str(project_dir / ".venv-monitoring/bin/python")
)


# Формируем безопасное имя каталога запуска
def get_run_folder(run_id):
    return hashlib.sha256(
        run_id.encode()
    ).hexdigest()


run_dir = "data/retraining/runs/{{ run_id | run_folder }}"

# Настраиваем DAG
with DAG(
    dag_id="credit_scoring_retraining",
    description="Автоматическое переобучение кредитного скоринга",
    start_date=pendulum.datetime(2026, 11, 30, tz="UTC"),
    schedule="0 3 * * *",
    catchup=False,
    max_active_runs=1,
    max_active_tasks=1,
    user_defined_filters={
        "run_folder": get_run_folder
    },
    default_args={
        "owner": "mlops",
        "retries": 0,
        "execution_timeout": timedelta(minutes=10)
    },
    tags=[
        "credit-scoring",
        "retraining",
        "mlops"
    ]
) as dag:

    # Создаем снимки входящих данных
    snapshot_data = BashOperator(
        task_id="snapshot_data",
        bash_command=(
            f"{python_path} "
            "-m src.retraining.snapshot_data "
            f'--run-dir "{run_dir}"'
        ),
        cwd=str(project_dir),
        do_xcom_push=False
    )

    # Проверяем новые данные
    check_new_data = BashOperator(
        task_id="check_new_data",
        bash_command=(
            f"{python_path} "
            "-m src.retraining.check_new_data "
            f'--new-data "{run_dir}/inputs/new_data.csv" '
            f'--output "{run_dir}/new_data_check.json"'
        ),
        cwd=str(project_dir),
        do_xcom_push=False
    )

    # Проверяем дрифт и качество модели
    check_monitoring = BashOperator(
        task_id="check_monitoring",
        bash_command=f"""
            set -e
            set -o pipefail

            if [ -f "{run_dir}/inputs/monitoring_data.csv" ]
            then

                {monitoring_python} \
                    -m src.retraining.check_drift \
                    --current-data "{run_dir}/inputs/monitoring_data.csv" \
                    --output-dir "{run_dir}/monitoring"

                {python_path} \
                    -m src.retraining.check_performance \
                    --current-data "{run_dir}/inputs/monitoring_data.csv" \
                    --output-dir "{run_dir}/monitoring"

                {python_path} \
                    -m src.retraining.check_drift_trigger \
                    --current-data "{run_dir}/inputs/monitoring_data.csv" \
                    --drift-report "{run_dir}/monitoring/data_drift.json" \
                    --performance-report "{run_dir}/monitoring/performance.json" \
                    --output "{run_dir}/monitoring/drift_decision.json"

            else

                echo "Данные мониторинга отсутствуют"

            fi
        """,
        cwd=str(project_dir),
        do_xcom_push=False
    )

    # Объединяем условия переобучения
    decide_retraining = BashOperator(
        task_id="decide_retraining",
        bash_command=(
            f"{python_path} "
            "-m src.retraining.decide_retraining "
            f'--run-dir "{run_dir}"'
        ),
        cwd=str(project_dir),
        do_xcom_push=False
    )

    # Определяем необходимость переобучения
    @task.branch(task_id="retraining_branch")
    def retraining_branch():

        context = get_current_context()

        folder = (
            project_dir
            / "data/retraining/runs"
            / get_run_folder(context["run_id"])
        )

        report = json.loads(
            (folder / "retraining_decision.json").read_text()
        )

        print("Причины переобучения:", report["reasons"])

        if report["retraining_required"] is True:
            return "accumulate_data"

        if report["retraining_required"] is False:
            return "skip_retraining"

        raise ValueError("Некорректное решение о переобучении")

    retraining_decision = retraining_branch()

    skip_retraining = EmptyOperator(
        task_id="skip_retraining"
    )

    # Накапливаем новые обучающие данные
    accumulate_data = BashOperator(
        task_id="accumulate_data",
        bash_command=(
            f"{python_path} "
            "-m src.retraining.accumulate_data "
            f'--run-dir "{run_dir}"'
        ),
        cwd=str(project_dir),
        do_xcom_push=False
    )

    # Подготавливаем обучающую выборку
    prepare_data = BashOperator(
        task_id="prepare_data",
        bash_command=f"""
            set -e
            set -o pipefail

            if [ -f "{run_dir}/accumulated_data.csv" ]
            then

                {python_path} \
                    -m src.retraining.prepare_data \
                    --run-dir "{run_dir}" \
                    --new-data "{run_dir}/accumulated_data.csv"

            else

                {python_path} \
                    -m src.retraining.prepare_data \
                    --run-dir "{run_dir}"

            fi
        """,
        cwd=str(project_dir),
        do_xcom_push=False
    )

    # Обучаем модель-кандидат
    train_candidate = BashOperator(
        task_id="train_candidate",
        bash_command=(
            f"{python_path} "
            "-m src.retraining.train_candidate "
            f'--run-dir "{run_dir}"'
        ),
        cwd=str(project_dir),
        do_xcom_push=False
    )

    # Экспортируем модель в ONNX
    export_candidate = BashOperator(
        task_id="export_candidate",
        bash_command=(
            f"{python_path} "
            "-m src.retraining.export_candidate "
            f'--run-dir "{run_dir}"'
        ),
        cwd=str(project_dir),
        do_xcom_push=False
    )

    # Сравниваем рабочую модель и кандидата
    validate_candidate = BashOperator(
        task_id="validate_candidate",
        bash_command=(
            f"{python_path} "
            "-m src.retraining.validate_candidate "
            f'--run-dir "{run_dir}"'
        ),
        cwd=str(project_dir),
        do_xcom_push=False
    )

    # Проверяем результат Quality Gate
    @task.branch(task_id="quality_gate")
    def quality_gate():

        context = get_current_context()

        folder = (
            project_dir
            / "data/retraining/runs"
            / get_run_folder(context["run_id"])
        )

        report = json.loads(
            (folder / "quality_gate.json").read_text()
        )

        print("Проверки качества:", report["checks"])

        if report["accepted"] is True:
            return "candidate_accepted"

        if report["accepted"] is False:
            return "candidate_rejected"

        raise ValueError("Некорректный результат Quality Gate")

    quality_decision = quality_gate()

    candidate_accepted = EmptyOperator(
        task_id="candidate_accepted"
    )

    candidate_rejected = EmptyOperator(
        task_id="candidate_rejected"
    )

    # Регистрируем качественного кандидата в MLflow
    register_candidate = BashOperator(
        task_id="register_candidate",
        bash_command=(
            f"{python_path} "
            "-m src.retraining.register_candidate "
            f'--run-dir "{run_dir}"'
        ),
        cwd=str(project_dir),
        do_xcom_push=False
    )

    # Сохраняем историю завершенного переобучения
    update_state = BashOperator(
        task_id="update_state",
        bash_command=(
            f"{python_path} "
            "-m src.retraining.update_state "
            f'--run-dir "{run_dir}"'
        ),
        cwd=str(project_dir),
        do_xcom_push=False,
        trigger_rule="none_failed_min_one_success"
    )

    # Определяем последовательность задач
    snapshot_data >> [check_new_data, check_monitoring]

    [check_new_data, check_monitoring] >> decide_retraining

    decide_retraining >> retraining_decision

    retraining_decision >> [accumulate_data, skip_retraining]

    (
        accumulate_data
        >> prepare_data
        >> train_candidate
        >> export_candidate
        >> validate_candidate
        >> quality_decision
    )

    quality_decision >> [
        candidate_accepted,
        candidate_rejected
    ]

    candidate_accepted >> register_candidate

    [
        register_candidate,
        candidate_rejected
    ] >> update_state
