
#!/usr/bin/env bash

set -e

# Переходим в корень проекта
cd "$(dirname "$0")/.."

# Настраиваем Airflow
export AIRFLOW_HOME="$PWD/.airflow"
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/airflow/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__CORE__EXECUTOR=LocalExecutor
export AIRFLOW__CORE__PARALLELISM=2
export AIRFLOW__CORE__MAX_ACTIVE_RUNS_PER_DAG=1

# Настраиваем локальный веб-интерфейс
export AIRFLOW__API__HOST=127.0.0.1
export AIRFLOW__API__PORT=8085
export AIRFLOW__CORE__EXECUTION_API_SERVER_URL=http://127.0.0.1:8085/execution/

# Используем отдельное окружение Airflow
export PATH="$PWD/.venv-airflow/bin:$PATH"

echo "Запускаем Apache Airflow"
echo "Веб-интерфейс: http://127.0.0.1:8085"

exec airflow standalone
