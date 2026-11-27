# Стадия установки зависимостей
FROM python:3.13-slim AS builder

WORKDIR /app

RUN python -m venv /opt/venv

ENV PATH="/opt/venv/bin:$PATH"

COPY requirements-api.txt .

RUN pip install --no-cache-dir -r requirements-api.txt


# Стадия загрузки модели из DVC
FROM python:3.13-slim AS dvc

WORKDIR /app

RUN pip install --no-cache-dir \
    dvc==3.67.1 \
    dvc-gdrive==3.0.1 \
    PyDrive2==1.21.3

COPY .dvc/config .dvc/config
COPY dvc.yaml dvc.lock ./

RUN dvc config core.no_scm true

RUN --mount=type=secret,id=dvc_config,target=/app/.dvc/config.local,required=true \
    --mount=type=secret,id=gdrive_credentials,required=true \
    GDRIVE_CREDENTIALS_DATA="$(cat /run/secrets/gdrive_credentials)" \
    dvc pull -r gdrive models/credit_nn.onnx models/preprocessor.pkl


# Стадия запуска приложения
FROM python:3.13-slim AS runtime

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv

ENV PATH="/opt/venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1

COPY src/ ./src/

COPY --from=dvc /app/models/credit_nn.onnx ./models/
COPY --from=dvc /app/models/preprocessor.pkl ./models/

RUN useradd --create-home appuser

USER appuser

EXPOSE 8000

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
