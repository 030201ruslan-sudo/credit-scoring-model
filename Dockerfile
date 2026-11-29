# Базовый образ с обновленными системными пакетами
FROM python:3.13-slim AS base

RUN apt-get update && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*


# Стадия установки зависимостей
FROM base AS builder

WORKDIR /app

RUN python -m venv /opt/venv

ENV PATH="/opt/venv/bin:$PATH"

COPY requirements-api.txt .

RUN pip install --no-cache-dir --upgrade pip==26.3 \
    && pip install --no-cache-dir -r requirements-api.txt


# Стадия загрузки модели из DVC
FROM base AS dvc

WORKDIR /app

RUN pip install --no-cache-dir --upgrade pip==26.3 \
    && pip install --no-cache-dir \
    dvc==3.67.1 \
    dvc-gdrive==3.0.1 \
    PyDrive2==1.21.1 \
    asyncssh==2.24.1 \
    cryptography==50.0.2 \
    pyopenssl==26.4.0

COPY .dvc/config .dvc/config
COPY dvc.yaml dvc.lock ./

RUN dvc config core.no_scm true

RUN --mount=type=secret,id=dvc_config,target=/app/.dvc/config.local,required=true \
    --mount=type=secret,id=gdrive_credentials,required=true \
    GDRIVE_CREDENTIALS_DATA="$(cat /run/secrets/gdrive_credentials)" \
    dvc pull -r gdrive models/credit_model.pkl models/credit_nn.onnx models/preprocessor.pkl


# Стадия запуска приложения
FROM base AS runtime

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv

ENV PATH="/opt/venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1

COPY src/ ./src/

COPY --from=dvc /app/models/credit_model.pkl ./models/
COPY --from=dvc /app/models/credit_nn.onnx ./models/
COPY --from=dvc /app/models/preprocessor.pkl ./models/

RUN /opt/venv/bin/python -m pip uninstall -y pip \
    && /usr/local/bin/python -m pip uninstall -y pip

RUN useradd --create-home appuser

USER appuser

EXPOSE 8000 8001

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
