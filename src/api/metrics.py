from prometheus_client import Counter, Gauge, Histogram

# Количество HTTP-запросов
HTTP_REQUESTS = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["method", "endpoint", "status"]
)

# Время обработки HTTP-запросов
HTTP_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=(
        0.001, 0.005, 0.01, 0.025,
        0.05, 0.1, 0.25, 0.5,
        1, 2.5, 5, 10
    )
)

# Количество активных запросов
HTTP_IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "Number of HTTP requests in progress"
)


# Количество предсказаний по классам
MODEL_PREDICTIONS = Counter(
    "model_predictions_total",
    "Total number of model predictions",
    ["prediction"]
)

# Время инференса модели
MODEL_INFERENCE_DURATION = Histogram(
    "model_inference_duration_seconds",
    "Model inference duration in seconds",
    buckets=(
        0.00001, 0.000025, 0.00005,
        0.0001, 0.00025, 0.0005,
        0.001, 0.005, 0.01,
        0.025, 0.05, 0.1, 0.5, 1
    )
)

# Ошибки инференса
MODEL_INFERENCE_ERRORS = Counter(
    "model_inference_errors_total",
    "Total number of model inference errors"
)

# Начальные значения счетчиков
MODEL_PREDICTIONS.labels(prediction="0")
MODEL_PREDICTIONS.labels(prediction="1")


# Количество запросов по версиям модели
AB_REQUESTS = Counter(
    "ab_requests_total",
    "Total number of A/B prediction requests",
    ["model_version"]
)

# Распределение прогнозов по версиям и классам
AB_PREDICTIONS = Counter(
    "ab_predictions_total",
    "Total number of A/B predictions",
    ["model_version", "prediction"]
)

# Время прогнозирования каждой модели с предобработкой
AB_INFERENCE_DURATION = Histogram(
    "ab_inference_duration_seconds",
    "A/B prediction duration including preprocessing",
    ["model_version"],
    buckets=(
        0.0001, 0.0005, 0.001, 0.005,
        0.01, 0.025, 0.05, 0.1,
        0.25, 0.5, 1, 2.5, 5
    )
)

# Ошибки прогнозирования
AB_INFERENCE_ERRORS = Counter(
    "ab_inference_errors_total",
    "Total number of A/B inference errors",
    ["model_version"]
)

# Начальные значения метрик
for version in ["A", "B"]:

    AB_REQUESTS.labels(model_version=version)

    AB_INFERENCE_DURATION.labels(model_version=version)

    AB_INFERENCE_ERRORS.labels(model_version=version)

    for prediction in ["0", "1"]:

        AB_PREDICTIONS.labels(
            model_version=version,
            prediction=prediction
        )
