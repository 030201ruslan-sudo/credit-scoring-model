# Credit Scoring Model

## Описание проекта

Итоговый проект по дисциплине "Автоматизация процессов разработки и тестирования моделей машинного обучения".

Цель проекта - создать автоматизированную систему для прогнозирования вероятности дефолта клиента по кредитной карте.

Для работы используется датасет **Default of Credit Card Clients** из UCI Machine Learning Repository.

## Основные этапы

1. Загрузка и подготовка данных.
2. Исследовательский анализ данных (EDA).
3. Проверка качества данных.
4. Обучение и настройка модели машинного обучения.
5. Отслеживание экспериментов с MLflow.
6. Контроль версий данных и моделей с DVC.
7. Автоматическое тестирование с pytest и GitHub Actions.
8. Создание API с FastAPI и запуск через Docker.
9. Мониторинг изменений распределения данных.

## Структура проекта

- `data/` - исходные и обработанные данные.
- `models/` - сохранённые модели.
- `notebooks/` - исследование данных.
- `src/data/` - подготовка и проверка данных.
- `src/features/` - создание новых признаков.
- `src/models/` - обучение моделей и предсказания.
- `src/api/` - API для получения предсказаний.
- `tests/` - автоматические тесты.
- `frontend/` - интерфейс Streamlit.
- `terraform/` - конфигурация инфраструктуры.
- `k8s/base/` - основные манифесты Kubernetes.
- `k8s/overlays/` - настройки окружений.
- `k8s/ci/` - скрипты CI/CD.
- `.github/workflows/` - конфигурация GitHub Actions.


## Установка и запуск

### 1. Установка зависимостей

Создать виртуальное окружение:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Установить библиотеки:

```bash
pip install -r requirements.txt
```

### 2. Подготовка данных и модели

Исходный датасет и обученная модель хранятся
в Google Drive под управлением DVC.

После установки зависимостей выполните:

```bash
dvc pull
```

Команда загружает необходимые файлы:

- `data/raw/UCI_Credit_Card.csv`
- `models/credit_model.pkl`

Для доступа к Google Drive необходимо пройти
авторизацию Google и иметь права на папку DVC.

Если файлы уже загружены, DVC сообщит:

`Everything is up to date.`


### Хранилище DVC

Датасет и обученная модель хранятся в Google Drive
под управлением DVC.

Ссылка на хранилище:

[Google Drive - Credit Scoring DVC](https://drive.google.com/drive/folders/1ff9pe5MsmWjMgkNag1l153Vo81lvBEmx?usp=sharing)

Для получения файлов выполните:

```bash
dvc pull
```

DVC восстанавливает:
- `data/raw/UCI_Credit_Card.csv`
- `data/processed/train.csv`
- `data/processed/test.csv`
- `models/credit_model.pkl`

Для выполнения `dvc pull` необходим доступ
к папке Google Drive и настроенная OAuth-авторизация.

Если настроить авторизацию DVC не удаётся,
исходный датасет можно получить из UCI Machine
Learning Repository, а модель обучить самостоятельно
командой `dvc repro` после загрузки исходных данных.


### 3. Проверка данных

```bash
python -m src.data.validation
```

### 4. Обучение модели

```bash
python -m src.models.train
```

Модель обучается методом Logistic Regression.
Для выбора параметра регуляризации используется GridSearchCV.
Результаты эксперимента сохраняются в MLflow.

### Просмотр экспериментов MLflow

После обучения модели результаты сохраняются
в локальной базе данных `mlflow.db`.

Для просмотра экспериментов выполните:

```bash
mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000
```

Откройте в браузере:

http://127.0.0.1:5000

Выберите эксперимент `Credit_Default_Prediction`.

В MLflow сохраняются:
- Параметры модели: `C`, `cv`.
- Метрики: ROC-AUC, Precision, Recall, F1-score.
- ROC-кривая.
- Обученная модель `credit_default_model`.

Файл `mlflow.db` не включён в GitHub.
Для создания нового эксперимента необходимо
повторно запустить обучение модели.


### Автоматизация через DVC

Подготовка данных и обучение модели объединены в DVC-пайплайн.

Для запуска выполните:

```bash
dvc repro
```

Пайплайн состоит из пяти этапов:

- `prepare` - подготовка данных.
- `train` - обучение Logistic Regression.
- `train_nn` - обучение нейронной сети.
- `export_onnx` - экспорт модели в ONNX.
- `quantize_onnx` - квантование модели.

Конфигурация находится в `dvc.yaml`.
Файл `dvc.lock` фиксирует версии данных и модели.

Если данные и код не изменились, DVC пропускает повторное выполнение стадий.

Для загрузки результатов в Google Drive:

```bash
dvc push
```

### Имитация новых клиентов

Запустите FastAPI:

```bash
export API_KEY="$(openssl rand -hex 32)"
python -m uvicorn src.api.main:app --port 8000
```

Во втором терминале выполните:

```bash
python -m src.monitoring.simulate
```

Скрипт предназначен для отправки 10 запросов в API.
После добавления авторизации необходимо проверить
его совместимость с заголовком X-API-Key.

### Мониторинг Data Drift

```bash
python -m src.monitoring.drift
```

Мониторинг рассчитывает KS statistic, p-value и PSI
для пяти признаков.

Результаты сохраняются в
`data/processed/drift_report.csv`.

Проверка использует две части исходного датасета
и демонстрирует принцип обнаружения Data Drift.

### 5. Запуск автоматических тестов

```bash
python -m pytest tests/ -v
```

Тесты проверяют валидацию данных, работу API
и статистический тест для обнаружения Data Drift.

### 6. Запуск API

```bash
export API_KEY="$(openssl rand -hex 32)"
uvicorn src.api.main:app --reload
```

Документация API доступна по адресу:

http://127.0.0.1:8000/docs

### 7. Запуск через Docker

Предварительно необходимо настроить DVC и доступ к Google Drive.

Сборка образов:

~~~bash
./build_docker.sh
~~~

Запуск backend:

~~~bash
export API_KEY="$(openssl rand -hex 32)"

docker network create scoring-network

docker run -d --rm --name scoring-backend --network scoring-network -e API_KEY -p 8000:8000 credit-scoring-backend:v5
~~~

Запуск frontend в том же терминале:

~~~bash
docker run -d --rm --name scoring-frontend --network scoring-network -e API_URL=http://scoring-backend:8000 -e API_KEY -p 8501:8501 credit-scoring-frontend:v4
~~~

Frontend: http://localhost:8501.

Swagger: http://localhost:8000/docs.

Для запросов к /predict необходимо передавать API-ключ
в заголовке X-API-Key.

Остановка контейнеров:

~~~bash
docker stop scoring-frontend scoring-backend
docker network rm scoring-network
~~~

### 8. Мониторинг Data Drift

```bash
python -m src.monitoring.drift
```

Программа сравнивает распределения пяти признаков
в двух частях исходного датасета.

Результаты сохраняются в файл:

`data/processed/drift_report.csv`

Это демонстрационная проверка, а не мониторинг
реального потока новых данных.

## Результаты модели

Используется Logistic Regression с предварительной
обработкой признаков.

На тестовой выборке получены следующие результаты:

- ROC-AUC: 0.7413
- Precision: 0.6552
- Recall: 0.2864
- F1-score: 0.3985

Разделение данных: 80% на обучение и 20% на тестирование.
Используется `random_state=42`.

## Автоматизация

В ветке mlops-production настроен CI/CD через GitHub Actions.

При отправке изменений автоматически выполняются сборка,
тестирование, проверка безопасности, развертывание
и мониторинг приложения.

Тесты API используют настоящую ONNX-модель,
которая загружается через DVC.

Подробное описание приведено в этапе 4.

## Итоговые результаты проекта

### Качество модели

Для прогнозирования дефолта использована Logistic Regression.

Датасет содержит 30 000 записей. Данные разделены
на обучающую (80%) и тестовую (20%) выборки.

На тестовой выборке получены результаты:

| Метрика | Значение |
|---|---|
| ROC-AUC | 0.7413 |
| Precision | 0.6552 |
| Recall | 0.2864 |
| F1-score | 0.3985 |

Лучший параметр регуляризации C = 1.
ROC-AUC при кросс-валидации = 0.7566.

Модель показывает умеренное качество разделения классов.
При этом Recall достаточно низкий: модель обнаруживает
около 29% клиентов, у которых фактически произошёл дефолт.


### Сравнение гиперпараметров в MLflow

С помощью GridSearchCV проверены четыре значения
параметра регуляризации Logistic Regression.

| C | ROC-AUC на кросс-валидации |
|---|---|
| 0.01 | 0.754201 |
| 0.1 | 0.756271 |
| 1 | 0.756636 |
| 10 | 0.756626 |

Лучший результат получен при C = 1.

Разница между C = 1 и C = 10 очень небольшая.
Увеличение C практически не улучшило качество модели.

Результаты всех четырёх вариантов сохранены
в отдельных запусках MLflow.

Итоговая модель с C = 1 показала ROC-AUC = 0.7413
на тестовой выборке.


### Автоматизация

Реализованы:

- DVC-пайплайн из пяти стадий.
- Сохранение экспериментов и модели в MLflow.
- Версионирование данных и модели через DVC и Google Drive.
- Автоматическое тестирование через pytest и GitHub Actions.
- Проверка качества Python-кода с помощью Ruff.
- Проверка схемы данных через Pandera.
- FastAPI для получения прогнозов.
- Запуск API в Docker-контейнере.

При последней локальной проверке успешно прошли 12 тестов.

### Мониторинг Data Drift

Для пяти признаков рассчитаны KS statistic, p-value и PSI.

| Признак | PSI |
|---|---|
| AGE | 0.0137 |
| LIMIT_BAL | 0.0071 |
| BILL_AMT1 | 0.0030 |
| PAY_AMT1 | 0.0013 |
| PAY_0 | 0.0116 |

Все значения PSI меньше 0.1, что указывает
на небольшой сдвиг распределений по выбранному критерию.

KS-тест обнаружил статистически значимые различия
для четырёх из пяти признаков.

В проекте также реализована имитация поступления
10 клиентских заявок через FastAPI.

### Ограничения

Мониторинг построен на двух частях исходного датасета,
а не на реальных данных за разные периоды.

В GitHub Actions проверка Pandera выполняется
на тестовых данных. Полный исходный датасет
в автоматической проверке не используется.

Тесты API выполняются с настоящей ONNX-моделью
и тестовым API-ключом.

Модель является учебным прототипом и не предназначена
для принятия реальных кредитных решений без
дополнительной проверки качества и надёжности.


---

## Промышленное развертывание модели (MLOps)

### Этап 1. Подготовка и оптимизация модели

Для дальнейшего развертывания была обучена полносвязная нейронная сеть на PyTorch.

Параметры обучения:

- Обучающая выборка: 24 000 объектов.
- Тестовая выборка: 6 000 объектов.
- Количество признаков после предобработки: 31.
- Архитектура: 31 → 64 → 32 → 1.
- Функция активации: ReLU.
- Функция потерь: BCEWithLogitsLoss.
- Оптимизатор: Adam.
- Learning rate: 0.001.
- Количество эпох: 200.
- Random seed: 42.

### Сравнение качества моделей

| Метрика | Logistic Regression | Neural Network FP32 | ONNX INT8 |
|---|---:|---:|---:|
| ROC-AUC | 0.7413 | 0.7636 | 0.7636 |
| Precision | 0.6552 | 0.6396 | 0.6412 |
| Recall | 0.2864 | 0.3677 | 0.3662 |
| F1-score | 0.3985 | 0.4670 | 0.4662 |

Нейронная сеть показала более высокие значения ROC-AUC, Recall и F1-score по сравнению с логистической регрессией.

Результаты являются предварительными, так как тестовая выборка использовалась при сравнении количества эпох обучения.

### Экспорт и оптимизация модели

Обученная модель экспортирована в формат ONNX. Для проверки корректности экспорта сравнивались результаты PyTorch и ONNX на 6000 объектах тестовой выборки.

- Максимальная разница логитов: 1.9073486e-06.
- Средняя разница логитов: 1.2931787e-07.
- Проверка np.allclose: True.

Дополнительно выполнено динамическое квантование INT8.

| Формат | Размер модели, КиБ |
|---|---:|
| PyTorch | 19 |
| ONNX FP32 | 16.91 |
| ONNX INT8 | 7.73 |

После квантования размер ONNX-модели уменьшился на 54.26%. Метрики качества практически не изменились.

### Локальное тестирование производительности

Тестирование проводилось на MacBook с процессором Apple M4. Использовался CPU и один вычислительный поток. Перед измерениями выполнялся прогрев моделей.

**Latency (мс на пакет):**

| Batch Size | PyTorch | ONNX FP32 | ONNX INT8 |
|---:|---:|---:|---:|
| 1 | 0.0071 | 0.0055 | 0.0064 |
| 32 | 0.0121 | 0.0077 | 0.0109 |
| 128 | 0.0161 | 0.0143 | 0.0238 |
| 1000 | 0.0398 | 0.0577 | 0.1376 |

**Throughput (объектов в секунду):**

| Batch Size | PyTorch | ONNX FP32 | ONNX INT8 |
|---:|---:|---:|---:|
| 1 | 139983 | 183247 | 156485 |
| 32 | 2638632 | 4147539 | 2929732 |
| 128 | 7948661 | 8933088 | 5387489 |
| 1000 | 25151961 | 17328143 | 7268300 |

ONNX FP32 показал лучшую скорость при обработке одиночных запросов и небольших пакетов. PyTorch оказался быстрее при размере пакета 1000. Квантованная модель занимает меньше места, но не дает прироста скорости относительно ONNX FP32 на используемом оборудовании.

Для дальнейшего развертывания предварительно выбрана модель ONNX FP32.

Измерения не учитывают предобработку данных, сетевые задержки и работу API. Тестирование на облачных CPU/GPU пока не проводилось.

### Воспроизводимость экспериментов

В существующий DVC-пайплайн добавлены следующие этапы:

- train_nn - обучение нейронной сети.
- export_onnx - экспорт модели в ONNX.
- quantize_onnx - динамическое квантование.

Для воспроизведения пайплайна:

```bash
dvc repro
```

Для тестирования производительности:

```bash
python -m src.models.benchmark
```

Для загрузки артефактов в удаленное хранилище:

```bash
dvc push
```

Обученные модели и предобработчик хранятся в Google Drive с использованием DVC. Исходный код и конфигурация пайплайна хранятся в Git.

---

## Этап 2. Infrastructure as Code

Для развертывания проекта используется локальная инфраструктура на базе Docker Desktop и Minikube. Управление ресурсами Kubernetes реализовано через Terraform.

### Используемые инструменты

| Инструмент | Версия |
|---|---|
| Terraform | 1.17.2 |
| Kubernetes Provider | 3.5.0 |
| Docker | 29.4.0 |
| Minikube | 1.39.0 |
| Kubernetes | 1.37.0 |
| Helm | 4.3.2 |

### Конфигурация инфраструктуры

При запуске Minikube указаны 4 CPU и 4 ГиБ памяти.
Фактические ресурсы узла при использовании Docker Desktop
могут отличаться. Для приложения установлены ResourceQuota.

Конфигурация Terraform находится в папке terraform.

Через Terraform созданы следующие ресурсы:

- Namespace - отдельное пространство имен credit-scoring.
- ResourceQuota - общие ограничения вычислительных ресурсов.
- LimitRange - стандартные запросы и ограничения ресурсов контейнеров.
- ServiceAccount - отдельная учетная запись для API без автоматического подключения токена.

### Ограничения ресурсов

| Ресурс | Значение |
|---|---:|
| CPU requests | 2 CPU |
| CPU limits | 4 CPU |
| Memory requests | 2 GiB |
| Memory limits | 3 GiB |
| Максимальное количество подов | 20 |

### Воспроизведение инфраструктуры

Запуск локального Kubernetes-кластера:

```bash
minikube start --driver=docker --cpus=4 --memory=4096
```

Создание ресурсов через Terraform:

```bash
terraform -chdir=terraform init
terraform -chdir=terraform validate
terraform -chdir=terraform plan
terraform -chdir=terraform apply
```

Проверка инфраструктуры:

```bash
kubectl get nodes
kubectl get pods -A
kubectl get resourcequota -n credit-scoring
kubectl get limitrange -n credit-scoring
kubectl get serviceaccounts -n credit-scoring
terraform -chdir=terraform state list
terraform -chdir=terraform plan
```

После создания ресурсов повторный запуск terraform plan подтвердил отсутствие расхождений между конфигурацией и фактическим состоянием инфраструктуры.

### Ограничения реализации

Инфраструктура развернута локально без использования платных облачных сервисов. Создание облачных CPU/GPU-инстансов и управляемого облачного Kubernetes не выполнялось.

Сетевая изоляция через NetworkPolicy реализована и проверена в Minikube и Kind. Проверены разрешенные подключения внутри окружений и блокировка прямых подключений между Staging и Production.

---

## Этап 3. Контейнеризация и оркестрация

Приложение разделено на два компонента:

- Backend - FastAPI, ONNX Runtime и предобработка данных.
- Frontend - пользовательский интерфейс на Streamlit.

### Архитектура приложения

```mermaid
flowchart TD
    A[Пользователь] --> B[Traefik Ingress]
    B --> C[Frontend Service]
    B --> D[Backend Service]
    C --> E[Streamlit Pod]
    E --> D
    D --> F[Backend Pod 1]
    D --> G[Backend Pod 2]
    H[ConfigMap] --> E
    I[Secret] --> E
    I --> F
    I --> G
```

### Docker

Для backend и frontend используются отдельные Docker-образы с многостадийной сборкой.

Backend использует общий образ Base и три основные стадии:

1. Builder - установка библиотек приложения.
2. DVC - получение ONNX-модели и предобработчика из Google Drive.
3. Runtime - запуск приложения.

Frontend использует Base, Builder и Runtime.

Оба приложения запускаются без прав root.

Размеры образов, измеренные на этапе 3 до обновления
системных пакетов и библиотек:

| Образ | Версия | Размер на диске | Content Size |
|---|---|---:|---:|
| credit-scoring-backend | v3 | 826 MB | 182 MB |
| credit-scoring-frontend | v2 | 825 MB | 183 MB |

### Интеграция DVC

Модель и предобработчик загружаются из Google Drive непосредственно во время сборки Docker-образа.

Для передачи учетных данных используются Docker BuildKit Secrets.

В конечном образе отсутствуют библиотеки DVC, локальная конфигурация DVC и переменная окружения GDRIVE_CREDENTIALS_DATA.

Контрольные суммы модели и предобработчика в образах v1 и v2 совпали.

Для сборки необходимо предварительно настроить DVC и авторизацию в Google Drive.

Скрипт сборки рассчитан на расположение учетных данных в macOS:

```bash
./build_docker.sh
```

### Kubernetes

Основные манифесты находятся в k8s/base.
Настройки окружений находятся в k8s/overlays.

| Файл | Назначение |
|---|---|
| backend-deployment.yaml | Deployment backend |
| backend-service.yaml | Service backend |
| frontend-deployment.yaml | Deployment frontend |
| frontend-service.yaml | Service frontend |
| configmap.yaml | Конфигурация приложения |
| ingress.yaml | Маршрутизация запросов |

В Production backend работает в двух репликах,
frontend в одной. В Staging используется по одной
реплике каждого компонента.

Для контейнеров настроены readiness и liveness probes, requests и limits вычислительных ресурсов.

Backend использует стратегию RollingUpdate:

- maxSurge: 1
- maxUnavailable: 0

### Ресурсы контейнеров

| Параметр | Backend Pod | Frontend Pod |
|---|---:|---:|
| CPU request | 200m | 200m |
| CPU limit | 500m | 500m |
| Memory request | 256Mi | 256Mi |
| Memory limit | 512Mi | 512Mi |

### ConfigMap и Secrets

Адрес backend передается во frontend через ConfigMap.

Для авторизации запросов используется API-ключ, который хранится в Kubernetes Secret.

Frontend передает ключ в заголовке X-API-Key. Backend проверяет ключ перед выполнением предсказания.

Настоящий ключ не хранится в репозитории.

### Развертывание приложения

Предварительно необходимо запустить Minikube и создать инфраструктуру через Terraform согласно этапу 2.

Загрузка образов:

```bash
minikube image load credit-scoring-backend:v5
minikube image load credit-scoring-frontend:v4
```

Создание отдельного Secret для каждого окружения
при первом развертывании:

~~~bash
kubectl create secret generic credit-scoring-secret --from-literal=API_KEY="$(openssl rand -hex 32)" -n credit-scoring-staging
~~~

Создание Secret для Production:

```bash
kubectl create secret generic credit-scoring-secret \
  --from-literal=API_KEY="$(openssl rand -hex 32)" \
  -n credit-scoring
```

Установка Ingress Controller:

```bash
minikube addons enable traefik
```

При проблемах со скачиванием образа Traefik:

```bash
docker pull traefik:v3.8.0
minikube image load traefik:v3.8.0
```

В кластере не должно быть другого контроллера, занимающего те же порты узла.

Применение Kubernetes-манифестов:

```bash
kubectl apply -k k8s/overlays/staging
kubectl apply -k k8s/overlays/production
```

Проверка состояния приложения:

```bash
kubectl get deployments,pods,services,ingress -n credit-scoring
```

### Доступ к приложению

Для локального доступа с macOS используются Traefik Ingress и port-forward:

```bash
kubectl port-forward -n kube-system service/traefik 8080:80
```

В файл /etc/hosts необходимо добавить строку:

```text
127.0.0.1 scoring.local api.scoring.local
127.0.0.1 staging.scoring.local api.staging.scoring.local
```

Адреса приложения:

- Frontend: http://scoring.local:8080
- Swagger: http://api.scoring.local:8080/docs
- Health Check: http://api.scoring.local:8080/health

### Результаты тестирования

| Проверка | Результат |
|---|---|
| Сборка Docker-образов | Успешно |
| Загрузка модели через DVC | Успешно |
| Совпадение контрольных сумм моделей | Успешно |
| Запуск backend в Docker | Успешно |
| Взаимодействие frontend и backend | Успешно |
| Развертывание в Kubernetes | Успешно |
| Rolling Update с v1 на v2 и v3 | Успешно |
| Запрос с правильным API-ключом | HTTP 200 |
| Запрос без API-ключа | HTTP 401 |
| Запрос с неправильным API-ключом | HTTP 401 |
| Backend Health Check через Ingress | HTTP 200 |
| Frontend Health Check через Ingress | HTTP 200 |
| Работа пользовательского интерфейса | Успешно |
| Автоматическое восстановление Pod | Успешно |

Для одного клиента из тестовой выборки получен одинаковый прогноз при запуске в Docker и Kubernetes:

- Предсказанный класс: 0.
- Вероятность дефолта: 0.09848462045192719.

При проверке пользовательского интерфейса с демонстрационными входными данными вероятность дефолта составила 20.35%.

Для проверки восстановления был удален один backend Pod. Kubernetes автоматически создал новую реплику и восстановил количество доступных реплик до двух. После восстановления API вернул HTTP 200.

### Ограничения реализации

Приложение развернуто в локальном одноузловом кластере Minikube.

Автоматическое восстановление Pod проверено, но отказоустойчивость при падении всего узла не обеспечивается.

Непрерывность обработки запросов непосредственно во время Rolling Update и восстановления Pod отдельно не измерялась.

Внешний доступ организован локально через HTTP без TLS. Приложение не опубликовано в интернете.

Для взаимодействия сервисов используется общий API-ключ без индивидуальной авторизации пользователей.


---

## Этап 4. CI/CD Pipeline

Для автоматизации сборки, тестирования и развертывания
используется GitHub Actions.

Конфигурация находится в .github/workflows/ci-cd.yml.
Pipeline запускается при отправке изменений
в ветку mlops-production.

### Архитектура CI/CD

~~~mermaid
flowchart TD
    A[Git Push] --> B[Build Docker images]
    B --> C[Test application]
    C --> D[Security scanning]
    D --> E[Create Kind cluster]
    E --> F[Deploy Staging]
    F --> G[Test Staging]
    G --> H[Deploy Production]
    H --> I[Test Production]
    I --> J[Monitor application]
    J --> K[Upload monitoring report]
    K --> L[Cleanup Kubernetes cluster]
~~~

### Сборка Docker-образов

Backend и frontend собираются отдельно.

ONNX-модель и предобработчик загружаются через DVC
во время сборки backend.

Для доступа к Google Drive используются GitHub Actions Secrets:

- DVC_CONFIG.
- GDRIVE_CREDENTIALS.

Учетные данные передаются через Docker BuildKit Secrets.
Конфигурация с учетными данными не хранится в Git.

Образы сохраняются в артефакт docker-images
и используются в последующих заданиях CI/CD.

| Компонент | Локальный тег |
|---|---|
| Backend | v5 |
| Frontend | v4 |

В GitHub Actions используется тег ci.

### Автоматическое тестирование

В Pipeline выполняются:

- Ruff - проверка Python-кода.
- Pytest - автоматические тесты.
- Pandera - проверка схемы данных.
- Health Checks - проверка доступности контейнеров.
- Smoke Tests - проверка приложения после развертывания.

Локально успешно выполнены 12 автоматических тестов.

Проверяются работа настоящей ONNX-модели, валидация
входных данных, прогнозирование и авторизация API.

### Проверка безопасности

| Инструмент | Назначение |
|---|---|
| Bandit | Проверка безопасности Python-кода |
| Pip-audit | Проверка Python-зависимостей |
| Trivy | Проверка Docker-образов |

Для уменьшения количества уязвимостей обновлены
системные пакеты и библиотеки.

Pip удален из рабочих окружений конечных образов,
так как не нужен для запуска приложения.

Результаты локальной проверки:

- Bandit не обнаружил проблем безопасности.
- Pip-audit не обнаружил известных уязвимостей
  в проверенных файлах зависимостей backend и frontend.
- Trivy не обнаружил исправимых уязвимостей HIGH
  и CRITICAL в актуальных образах.

В полном локальном отчете Trivy оставалось по 53 записи
HIGH и CRITICAL для каждого образа без доступного исправления.

В окружении разработки обнаружены две записи
об уязвимости diskcache 5.6.3 без доступного исправления.
Эта библиотека не входит в runtime приложения.

При обнаружении исправимых уязвимостей HIGH и CRITICAL
в Docker-образах дальнейшее выполнение Pipeline блокируется.

Отчеты сохраняются в артефакт security-reports.

Результаты проверок зависят от актуальности баз
уязвимостей и не гарантируют полную безопасность.

### Окружения Staging и Production

Для управления конфигурациями используется Kustomize.

| Параметр | Staging | Production |
|---|---|---|
| Namespace | credit-scoring-staging | credit-scoring |
| Backend replicas | 1 | 2 |
| Frontend replicas | 1 | 1 |
| CPU requests quota | 1 CPU | 2 CPU |
| CPU limits quota | 2 CPU | 4 CPU |
| Memory requests quota | 1 GiB | 2 GiB |
| Memory limits quota | 2 GiB | 3 GiB |
| Pod quota | 10 | 20 |

Локальные Namespace, ResourceQuota, LimitRange
и ServiceAccount создаются через Terraform.

В CI/CD создается временный двухузловой
Kubernetes-кластер Kind.

Сначала приложение развертывается в Staging.
После успешных Smoke Tests выполняется
развертывание в Production.

Если тестирование Staging завершается ошибкой,
Production не развертывается.

Для каждого окружения создается отдельный API-ключ.

### Локальное развертывание

После подготовки Minikube, Terraform, Docker-образов,
Secrets и Ingress Controller согласно этапам 2 и 3:

~~~bash
kubectl apply -k k8s/overlays/staging
kubectl apply -k k8s/overlays/production
~~~

Адреса Staging:

- Frontend: http://staging.scoring.local:8080
- Swagger: http://api.staging.scoring.local:8080/docs

Адреса Production:

- Frontend: http://scoring.local:8080
- Swagger: http://api.scoring.local:8080/docs

### Smoke Tests

~~~bash
bash k8s/ci/smoke-test.sh credit-scoring-staging
bash k8s/ci/smoke-test.sh credit-scoring
~~~

Проверяются доступность backend и frontend,
получение прогноза, допустимый диапазон вероятности,
соответствие класса порогу классификации
и отклонение запроса с неправильным API-ключом.

Для подключения к Kubernetes Services предусмотрено
до 15 попыток с интервалом 2 секунды.

### Мониторинг после развертывания

Мониторинг реализован в k8s/ci/monitor.sh.

Выполняются три цикла проверок с паузой 10 секунд.

Проверяются состояние Deployment, доступность реплик,
количество перезапусков контейнеров и Smoke Tests.

Локальный запуск:

~~~bash
bash k8s/ci/monitor.sh
~~~

В GitHub Actions мониторинг выполняется внутри Deploy job
до удаления временного Kubernetes-кластера.

Результаты сохраняются в monitoring.log
и загружаются в артефакт monitoring-report.

### Результаты CI/CD

Успешный запуск от 27.11.2026:

https://github.com/030201ruslan-sudo/credit-scoring-model/actions/runs/46065824182

| Задание | Время | Результат |
|---|---|---|
| Build Docker images | 1 мин 48 сек | Success |
| Test application | 1 мин 23 сек | Success |
| Security scanning | 57 сек | Success |
| Deploy to Kubernetes | 2 мин 14 сек | Success |

Результаты мониторинга:

| Показатель | Staging | Production |
|---|---|---|
| Доступные реплики backend | 1/1 | 2/2 |
| Доступные реплики frontend | 1/1 | 1/1 |
| Перезапуски контейнеров | 0 | 0 |
| Smoke Tests | 3/3 | 3/3 |
| Предсказанный класс | 0 | 0 |
| Вероятность дефолта | 0.2035359293 | 0.2035359293 |

На локальном MacBook вероятность дефолта
для тех же данных составила 0.2035359442.
Разница небольшая, предсказанный класс совпадает.

### Артефакты CI/CD

| Артефакт | Содержимое | Срок хранения |
|---|---|---|
| docker-images | Docker-образы | 3 дня |
| security-reports | Отчеты безопасности | 14 дней |
| monitoring-report | Журнал мониторинга | 14 дней |

Просмотр последнего запуска:

~~~bash
gh run list --branch mlops-production --limit 1
~~~

Просмотр подтвержденного запуска:

~~~bash
gh run view 46065824182
~~~

Получение отчета мониторинга:

~~~bash
mkdir -p reports/monitoring
gh run download 46065824182 --name monitoring-report --dir reports/monitoring
~~~

Локальные отчеты исключены из Git через .gitignore.

### Ограничения реализации

Staging и Production в GitHub Actions являются
демонстрационными окружениями в кластере Kind.

После завершения Pipeline кластер автоматически удаляется.

Постоянное облачное Production-окружение не развернуто.
Локальный Minikube работает отдельно от GitHub Actions.

В CI-кластере проверяются внутренние Kubernetes Services,
а не внешний доступ через Ingress.

Blue-Green, Canary Deployment и автоматический rollback
не реализованы.

Мониторинг после развертывания является краткосрочным.
Постоянный сбор метрик, централизованное логирование
и оповещения относятся к следующему этапу проекта.

Проект предназначен для учебных целей.

## Нагрузочное тестирование API

Для выбора ресурсов Backend проведено 12 нагрузочных
экспериментов с использованием Locust.

Сравнивались четыре конфигурации:

- A: одна реплика с лимитом 250m CPU.
- B: одна реплика с лимитом 500m CPU.
- C: одна реплика с лимитом 1000m CPU.
- D: две реплики с лимитом 500m CPU на каждую.

Каждая конфигурация проверялась при нагрузке
в 10, 25 и 50 виртуальных пользователей.

По итоговым CSV-файлам обработано 171856 запросов,
зафиксировано 2 ошибки в конфигурации A.

Лучшие задержки получены в конфигурации D
при нагрузке в 50 пользователей:

| Метрика | Значение |
|---|---:|
| Throughput | 159.80 RPS |
| Average response time | 5.19 ms |
| p95 | 9 ms |
| p99 | 12 ms |
| Failed requests | 0 |
| CPU usage | 468m |
| Memory usage | 270 MiB |

![Load testing throughput](benchmarks/results/rps.png)

### Выбранные ресурсы

| Параметр Backend | Staging | Production |
|---|---:|---:|
| Реплики | 1 | 2 |
| CPU request на реплику | 200m | 200m |
| CPU limit на реплику | 500m | 500m |
| Memory request на реплику | 256Mi | 256Mi |
| Memory limit на реплику | 512Mi | 512Mi |

Выбранные ресурсы соответствуют действующим
конфигурациям Kubernetes.

После завершения нагрузочного тестирования
оба окружения успешно прошли Smoke Tests.

Подробная методика, результаты, графики и ограничения:
[Benchmark report](benchmarks/README.md).

Тестирование проведено локально в Minikube.
Отдельные облачные CPU/GPU-инстансы не тестировались.

## Облачная инфраструктура Terraform

Дополнительно подготовлена модульная конфигурация
инфраструктуры Yandex Cloud.

Реализованы четыре модуля:

- VPC.
- Managed Kubernetes.
- Object Storage.
- Monitoring.

Предусмотрены CPU и GPU Node Groups, сервисные
аккаунты, IAM-роли и Security Groups.

Для удаленного Terraform State подготовлены
отдельный Bootstrap и шаблон S3 Backend.

Все модули и Bootstrap успешно прошли
проверку terraform validate.

Облачная инфраструктура фактически не развертывалась.
Действующая локальная инфраструктура Minikube
сохранена без изменений.

Подробное описание:
[Cloud Terraform](terraform/cloud/README.md).

## Сетевая безопасность Kubernetes

Для ограничения сетевого доступа используются
Kubernetes Network Policies.

Политики описаны в файле:

`k8s/base/network-policies.yaml`

Через Kustomize они применяются отдельно
для Staging и Production.

### Сетевые политики

| Политика | Назначение |
|---|---|
| default-deny-ingress | Запрет входящего трафика по умолчанию |
| allow-backend-ingress | Разрешенные соединения с Backend |
| allow-frontend-ingress | Разрешенные соединения с Frontend |

В каждом окружении действуют три сетевые политики.

### Правила доступа

| Источник | Получатель | Результат |
|---|---|---|
| Frontend | Backend своего окружения | Разрешено |
| Backend | Backend своего окружения | Разрешено |
| Backend | Frontend своего окружения | Разрешено |
| Traefik | Backend | Разрешено |
| Traefik | Frontend | Разрешено |
| Staging Backend | Production Backend | Запрещено |
| Staging Backend | Production Frontend | Запрещено |
| Production Backend | Staging Backend | Запрещено |
| Production Backend | Staging Frontend | Запрещено |

Доступ Backend к Frontend необходим для Smoke Tests.

### Проверка поддержки Network Policies

В локальном Minikube используется сетевой плагин:

`kindest/kindnetd:v20260820-69b56db7`

Поддержка входящих сетевых политик проверена
на отдельном тестовом пространстве имен.

| Условие | Результат |
|---|---|
| До применения политики | HTTP 200 |
| После применения политики | Timeout |
| После удаления политики | HTTP 200 |

После эксперимента тестовое пространство имен удалено.

### Результаты тестирования приложения

| Проверка | Результат |
|---|---|
| Network Policies | 6 из 6 |
| Проверки DNS | 4 из 4 |
| Проверки блокировки соединений | 4 из 4 |
| Staging Smoke Tests | Passed |
| Production Smoke Tests | Passed |
| Backend Health через Ingress | OK |
| Frontend Health через Ingress | OK |
| API Authentication | OK |
| Работающие Pod | 5 из 5 |
| Перезапуски контейнеров | 0 |

Вероятность дефолта на тестовых данных
после применения политик не изменилась.

### Автоматизированное тестирование

Для повторной проверки сетевой безопасности:

~~~bash
bash k8s/ci/test-network-policies.sh
~~~

Скрипт проверяет наличие политик, работу приложения,
разрешение DNS-имен и блокировку прямых соединений
между окружениями.

В GitHub Actions добавлен этап Test network policies.

Он выполняется после развертывания и проверки
Production, перед этапом мониторинга.

При нарушении сетевой изоляции скрипт
завершается с ненулевым кодом возврата.

### Ограничения

- Исходящий трафик пока не ограничивается.
- Изоляция проверена для прямых соединений.
- Доступ через общий Ingress остается возможным.
- TLS для локального Ingress не настроен.
- Проверка выполнена в локальном Minikube.
- Работа политик в облачном Kubernetes не проверялась.
- Проверки Network Policies успешно выполнены
  в GitHub Actions, run 46138342552.

## Проверка воспроизводимости DVC Pipeline

28 ноября 2026 года после обновления зависимостей
и исправления замечаний Ruff выполнено повторное
воспроизведение DVC Pipeline.

Повторно выполнены этапы train, train_nn,
export_onnx и quantize_onnx.

Все метрики моделей совпали с предыдущими результатами.

Контрольные суммы SHA-256 всех пяти артефактов
до и после воспроизведения полностью совпали.

Проверка ONNX также пройдена успешно.

Результаты:

- DVC Pipeline актуален.
- Все пять артефактов идентичны предыдущим версиям.
- Google Drive Remote синхронизирован.
- Все 12 Python-тестов пройдены.
- Все проверки Ruff пройдены.

Результаты предыдущих экспериментов сохранены.

## Обоснование выбора инфраструктуры

В качестве целевой облачной платформы выбран
Yandex Cloud, поскольку он поддерживает Terraform,
Managed Kubernetes, CPU/GPU Node Groups,
Object Storage и Monitoring.

Практическое развертывание выполнено локально
в Minikube, а автоматизированное тестирование
развертывания выполняется в Kind через GitHub Actions.

Такой подход позволяет проверять работу приложения
и инфраструктуры без расходов на облачные ресурсы.

Реальное облачное развертывание не выполнялось
с учетом разъяснения преподавателя от 26.11.2026.

Подробное обоснование приведено в документации:
[Cloud Terraform](terraform/cloud/README.md).

## CPU/GPU Benchmark

Дополнительно проведено сравнение инференса
на Intel Xeon и NVIDIA Tesla T4 в Google Colab.

Проверено 20 конфигураций и выполнено
20000 измерений без учета прогрева.

ONNX FP32 CPU показал минимальное среднее
время инференса при всех проверенных батчах.

Результаты подтвердили выбор CPU
для сервиса кредитного скоринга.

Подробный отчет, графики, результаты и Notebook:
[CPU/GPU Benchmark](benchmarks/cpu_gpu/README.md).

Логи проверок Terraform:
[Terraform Evidence](terraform/evidence/).

## Этап 5. Мониторинг и логирование

### Архитектура мониторинга

Для мониторинга приложения и инфраструктуры используются
Prometheus, Grafana, Loki и Alloy.

Мониторинг охватывает два окружения: production и staging.

- Prometheus собирает метрики приложения и Kubernetes.
- Alloy собирает и фильтрует логи контейнеров.
- Loki обеспечивает централизованное хранение логов.
- Grafana визуализирует метрики и логи, управляет алертами.
- Kube State Metrics собирает метрики объектов Kubernetes.
- Node Exporter собирает метрики ресурсов узла.

### Используемые компоненты

| Компонент | Версия приложения | Версия Helm-чарта |
|---|---|---|
| Prometheus | 3.16.0 | 31.0.0 |
| Grafana | 13.3.2 | 14.6.1 |
| Loki | 3.7.11 | 21.6.4 |
| Alloy | 1.22.0 | 1.16.0 |
| Kube State Metrics | 2.20.0 | Зависимость Prometheus |
| Node Exporter | 1.13.1 | Зависимость Prometheus |

### Метрики приложения

Для сбора метрик используется prometheus-client.
Метрики доступны на отдельном порту 8001.
Основной API работает на порту 8000.

| Метрика | Назначение |
|---|---|
| http_requests_total | Количество HTTP-запросов |
| http_request_duration_seconds | Продолжительность запросов |
| http_requests_in_progress | Количество активных запросов |
| model_predictions_total | Количество прогнозов по классам |
| model_inference_duration_seconds | Время инференса |
| model_inference_errors_total | Количество ошибок инференса |

Prometheus автоматически обнаруживает backend Pod
в обоих окружениях.

### Дашборды Grafana

| Дашборд | Источник | Панелей |
|---|---|---:|
| Application and ML Monitoring | Prometheus | 10 |
| Kubernetes Infrastructure | Prometheus | 12 |
| Application Logs | Loki | 8 |
| Всего | | 30 |

Конфигурации дашбордов находятся в каталоге
k8s/monitoring/grafana/dashboards.

### Централизованное логирование

Alloy собирает логи backend и frontend в обоих окружениях.

Настроена фильтрация успешных health checks и сообщений
с признаками конфиденциальных данных.

Права Alloy ограничены средствами RBAC.
Сетевой доступ к Loki ограничен через NetworkPolicy.

### Постоянное хранение данных

| Компонент | Размер PVC |
|---|---:|
| Prometheus | 5 GiB |
| Grafana | 2 GiB |
| Loki | 5 GiB |
| Всего | 12 GiB |

Срок хранения метрик и логов настроен на 7 дней.

### Настройка алертов

Для управления алертами используется Grafana Alerting.

| Алерт | Источник | Условие | Длительность |
|---|---|---|---|
| BackendUnavailable | Prometheus | Недостаточно доступных реплик | 1 мин |
| HighHTTPErrorRate | Prometheus | HTTP 5xx выше 5% | 2 мин |
| HighPredictionLatency | Prometheus | P95 выше 500 мс | 2 мин |
| ModelInferenceErrors | Prometheus | Ошибки инференса | 1 мин |
| HighCPUUsage | Prometheus | CPU выше 80% | 5 мин |
| HighMemoryUsage | Prometheus | RAM выше 85% | 5 мин |
| ApplicationErrorLogs | Loki | Наличие записей ERROR | 1 мин |
| BackendHTTP5xxLogs | Loki | Наличие записей HTTP 5xx | 1 мин |

Интервал вычисления правил составляет 30 секунд.

Конфигурация правил хранится в файле
`k8s/monitoring/grafana/alerting.yaml`.

Проверено фактическое срабатывание двух алертов:

- ApplicationErrorLogs;
- BackendUnavailable.

В обоих случаях подтвержден жизненный цикл:
Normal, Pending, Firing и возвращение в Normal.

Эксперименты проводились в staging.
После восстановления приложения smoke tests
обоих окружений успешно пройдены.

### Развертывание мониторинга

Перед установкой необходимо:

- запустить Minikube;
- развернуть приложение в production и staging;
- активировать виртуальное окружение Python;
- установить Helm и kubectl;
- проверить наличие StorageClass standard.

Команда автоматического развертывания:

    bash k8s/monitoring/install.sh

Скрипт устанавливает все компоненты мониторинга,
настраивает права доступа, источники данных,
постоянные хранилища, дашборды и алерты.

При отсутствии Secret Grafana пароль создается автоматически.
При повторном развертывании существующий пароль сохраняется.

### Доступ к системе мониторинга

Команды выполняются в отдельных терминалах.

Prometheus:

    kubectl port-forward -n monitoring --address 127.0.0.1 service/prometheus-server 9090:80

Grafana:

    kubectl port-forward -n monitoring --address 127.0.0.1 service/grafana 3000:80

Loki:

    kubectl port-forward -n monitoring --address 127.0.0.1 service/loki 3100:3100

Интерфейсы:

- Prometheus: http://127.0.0.1:9090
- Grafana: http://127.0.0.1:3000
- Grafana Alerting: http://127.0.0.1:3000/alerting/list

Имя пользователя Grafana: admin.

Получение пароля в буфер обмена macOS:

    kubectl get secret grafana-admin -n monitoring -o jsonpath='{.data.admin-password}' | base64 -D | pbcopy

Пароль не хранится в исходном коде.

### Проверка системы мониторинга

При активном пробросе портов:

    python k8s/monitoring/prometheus/verify_metrics.py
    python k8s/monitoring/grafana/verify_grafana.py
    python k8s/monitoring/grafana/verify_loki_datasource.py
    python k8s/monitoring/loki/verify_application_logs.py

Для проверки прикладных логов необходимо предварительно
выполнить прогнозирование через frontend в обоих окружениях.

### Реагирование на инциденты

Инструкция по диагностике и восстановлению:

[Incident Runbook](k8s/monitoring/INCIDENT_RUNBOOK.md).

В инструкции описаны все восемь правил алертов,
порядок реагирования, команды диагностики
и результаты тестирования.

### Результаты тестирования мониторинга

| Проверка | Результат |
|---|---|
| Prometheus targets | 12/12 |
| Проверки PromQL | 12/12 |
| Grafana PromQL | 6/6 |
| Запросы LogQL | 9/9 |
| Комбинации фильтров логирования | 4/4 |
| Источники логирования | 5/5 |
| Дашборды Grafana | 3/3 |
| Панели мониторинга | 30 |
| Зарегистрированные алерты | 8/8 |
| Проверенные жизненные циклы алертов | 2 из 8 |
| Фильтрация искусственного секрета | Успешно |
| Сетевая изоляция Loki | Успешно |
| Повторное развертывание | Успешно |
| Сохранение PVC | 3/3 |
| Сохранение пароля Grafana | Успешно |
| Smoke tests production и staging | Пройдены |

### Потребление ресурсов мониторинга

Замер выполнен 28 ноября 2026 года после повторного
развертывания системы мониторинга.

| Компонент | CPU | RAM |
|---|---:|---:|
| Prometheus | 9m | 345 MiB |
| Grafana | 14m | 375 MiB |
| Loki | 7m | 96 MiB |
| Alloy | 4m | 59 MiB |
| Kube State Metrics | 2m | 25 MiB |
| Node Exporter | 3m | 23 MiB |
| Всего | 39m | 923 MiB |

Загрузка CPU кластера составила 2%.
Использование оперативной памяти составило 46%.

Значения отражают текущую нагрузку в момент замера,
а не максимальное потребление ресурсов.

### Ограничения системы мониторинга

- Мониторинг проверен в локальном кластере Minikube.
- Проверено повторное развертывание в существующем кластере.
- Установка с нуля отдельно не тестировалась.
- Внешняя доставка уведомлений не настроена.
- Проверено фактическое срабатывание двух из восьми алертов.
- Пороговые значения выбраны для учебного проекта.
- Фильтрация логов не гарантирует обнаружение всех секретов.
- Loki работает без собственной аутентификации.
- Доступ к Loki ограничен через NetworkPolicy.
- Удаление данных по истечении срока хранения не проверялось.
- Высокая доступность мониторинга в облаке не проверялась.
- Визуальная проверка всех панелей отдельно не зафиксирована.
