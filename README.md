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

## Этап 6. Мониторинг дрифта и управление моделями

На данном этапе реализован мониторинг качества данных и моделей с использованием Evidently AI, Prometheus и Grafana. Также реализован механизм A/B-тестирования двух версий модели кредитного скоринга.

### Архитектура ML-мониторинга

```mermaid
flowchart TD
    A[Reference Dataset] --> C[Evidently AI]
    B[Current Dataset] --> C
    C --> D[Data Drift]
    C --> E[Prediction Drift]
    C --> F[Model Performance]
    B --> G[Concept Drift Analysis]
    D --> H[CSV Reports]
    E --> H
    F --> H
    G --> H
    C --> I[HTML Reports]
    H --> J[ML Monitoring Exporter]
    J --> K[Prometheus]
    K --> L[Grafana]
    L --> M[ML Alerts]
```

Отчеты формируются локально. Агрегированные результаты передаются в Kubernetes через ConfigMap и публикуются отдельным Prometheus Exporter.

Экспериментальные метрики имеют метку `environment="experiment"` и не смешиваются с метриками Production и Staging.

### Используемые инструменты

| Компонент | Назначение |
|---|---|
| Evidently AI 0.7.23 | Анализ дрифта и качества |
| pandas 2.3.3 | Подготовка данных |
| NumPy 2.2.6 | Вычисления |
| SciPy 1.15.3 | Статистические методы в окружении Evidently |
| scikit-learn | Метрики классификации |
| Prometheus | Сбор метрик |
| Grafana | Визуализация и алерты |
| Docker | Контейнеризация ML Exporter |
| Kubernetes | Развертывание компонентов |
| FastAPI | A/B API |

Для Evidently создано отдельное виртуальное окружение `.venv-monitoring` из-за несовместимости версий зависимостей основного приложения.

### Подготовка эталонных и текущих данных

| Выборка | Наблюдения | Признаки |
|---|---:|---:|
| Reference | 24000 | 23 |
| Current Normal | 6000 | 23 |
| Current Data Drift | 6000 | 23 |
| Current Concept Drift | 6000 | 23 |

Идентификатор клиента исключается из анализа.

Используются 14 числовых и 9 категориальных признаков.

Подготовлены три сценария:

- normal - исходная тестовая выборка;
- data_drift - искусственное изменение числовых признаков;
- concept_drift - перемешивание целевой переменной.

В сценарии Concept Drift изменились значения целевой переменной у 2064 наблюдений. Распределение классов сохранилось.

### Data Drift

Для обнаружения изменений используется DataDriftPreset из Evidently AI. Порог доли изменившихся признаков составляет 0.5.

| Сценарий | Изменившиеся признаки | Доля | Drift |
|---|---:|---:|---|
| normal | 0 из 23 | 0% | Нет |
| data_drift | 14 из 23 | 60.87% | Да |
| concept_drift | 0 из 23 | 0% | Нет |

Data Drift успешно обнаружен в искусственно подготовленном сценарии.

[Результаты Data Drift](reports/stage6/drift/data_drift_summary.csv)

### Prediction Drift

Проверяются распределения предсказанных классов и вероятностей дефолта.

Для вероятностей используется нормализованное расстояние Wasserstein, для классов - расстояние Jensen-Shannon.

| Сценарий | Probability Drift Score | Prediction Drift Score |
|---|---:|---:|
| normal | 0.012646 | 0.003168 |
| data_drift | 0.053937 | 0.009059 |
| concept_drift | 0.012646 | 0.003168 |

Порог обнаружения дрифта составляет 0.1.

Во всех трех сценариях Prediction Drift не обнаружен.

[Результаты Prediction Drift](reports/stage6/drift/prediction_drift_summary.csv)

### Concept Drift

В экспериментальном сценарии признаки остаются неизменными, а целевая переменная перемешивается.

Для оценки используется снижение ROC-AUC и точный критерий Мак-Немара.

| Показатель | Значение |
|---|---:|
| ROC-AUC normal | 0.763551 |
| ROC-AUC concept_drift | 0.502120 |
| Снижение ROC-AUC | 0.261430 |
| p-value | 1.72648e-46 |

Условия обнаружения:

- p-value меньше 0.05;
- снижение ROC-AUC больше 0.05.

Оба условия выполнены.

Данный метод является экспериментальным индикатором изменения связи признаков с целевой переменной, а не универсальным тестом Concept Drift.

[Результаты Concept Drift](reports/stage6/drift/concept_drift_summary.csv)

### Model Performance Decay

| Метрика | Normal | Data Drift | Concept Drift |
|---|---:|---:|---:|
| ROC-AUC | 0.763551 | 0.755866 | 0.502120 |
| Accuracy | 0.814333 | 0.814833 | 0.706667 |
| Precision | 0.639581 | 0.647945 | 0.216252 |
| Recall | 0.367747 | 0.356443 | 0.124341 |
| F1-score | 0.466986 | 0.459893 | 0.157895 |
| Log Loss | 0.440518 | 0.445715 | 0.630990 |

Деградация фиксируется при снижении ROC-AUC более чем на 0.05 относительно нормальной тестовой выборки.

Деградация обнаружена в сценарии Concept Drift.

[Результаты мониторинга качества](reports/stage6/drift/model_performance_summary.csv)

### Отчеты Evidently AI

Формируются девять HTML-отчетов:

- три отчета Data Drift;
- три отчета Prediction Drift;
- три отчета качества классификации.

Отчеты сохраняются в `data/monitoring/reports/`.

Полные HTML-отчеты не включены в Git. Для их воспроизведения используются скрипты из `src/monitoring/`.

Агрегированные результаты доступны в [reports/stage6/drift](reports/stage6/drift/).

### Интеграция с Prometheus

Для публикации результатов создан отдельный ML Monitoring Exporter.

Основные файлы:

- `src/monitoring/exporter.py`;
- `Dockerfile.monitoring`;
- `k8s/monitoring/ml-exporter/`.

Exporter читает CSV-отчеты при запуске и публикует метрики на порту 8002.

| Метрика | Назначение |
|---|---|
| ml_data_drift_detected | Наличие Data Drift |
| ml_data_drift_share | Доля изменившихся признаков |
| ml_drifted_features | Количество изменившихся признаков |
| ml_prediction_drift_score | Оценка Prediction Drift |
| ml_prediction_drift_threshold | Порог Prediction Drift |
| ml_prediction_drift_detected | Наличие Prediction Drift |
| ml_concept_drift_detected | Индикатор Concept Drift |
| ml_concept_drift_p_value | p-value |
| ml_model_roc_auc | ROC-AUC |
| ml_model_accuracy | Accuracy |
| ml_model_precision | Precision |
| ml_model_recall | Recall |
| ml_model_f1 | F1-score |
| ml_model_log_loss | Log Loss |
| ml_model_roc_auc_drop | Снижение ROC-AUC |
| ml_model_performance_decay | Индикатор деградации |
| ml_monitoring_last_run_timestamp_seconds | Время формирования отчетов |

Реализовано 17 семейств ML-метрик и 51 временной ряд.

Exporter работает в отдельном Deployment в namespace monitoring.

Контейнер запускается без root-прав, с файловой системой только для чтения и ограниченными ресурсами.

Доступ к метрикам разрешен Prometheus через Network Policy.

### ML Dashboard в Grafana

Создан дашборд Credit Scoring - ML Quality and Drift Monitoring.

UID: `credit-scoring-ml-quality`.

Дашборд содержит 17 панелей и 18 PromQL-запросов.

Реализована фильтрация по экспериментальным сценариям.

Проверено 126 комбинаций запросов и фильтров через Grafana API.

Для доступа используется port-forward:

```bash
kubectl port-forward -n monitoring svc/grafana 3000:80
```

Адрес дашборда:

http://localhost:3000/d/credit-scoring-ml-quality

### Алерты ML-мониторинга

| Алерт | Условие | Severity |
|---|---|---|
| MLDataDriftDetected | Обнаружен Data Drift | warning |
| MLPredictionDriftDetected | Обнаружен Prediction Drift | warning |
| MLConceptDriftDetected | Обнаружен Concept Drift | critical |
| MLPerformanceDecay | Деградация качества | critical |
| MLMonitoringExporterDown | Exporter недоступен | critical |
| MLMonitoringReportsStale | Возраст отчетов более 24 часов | warning |

Вместе с предыдущим этапом настроено 14 правил Grafana Alerting.

Для проверки ML Exporter временно отключался. Подтвержден переход алерта из нормального состояния в Pending, Firing и обратно после восстановления Exporter.

Инструкции по реагированию на инциденты находятся в [INCIDENT_RUNBOOK.md](k8s/monitoring/INCIDENT_RUNBOOK.md).

### Управление версиями моделей

Для A/B-тестирования используются две версии модели.

| Версия | Алгоритм | Файл |
|---|---|---|
| A | Logistic Regression | models/credit_model.pkl |
| B | Neural Network ONNX FP32 | models/credit_nn.onnx |

Для модели B используется сохраненный препроцессор `models/preprocessor.pkl`.

Все три файла загружаются из DVC при сборке Docker-образа backend.

Контрольные суммы файлов внутри Docker совпадают с локальными оригиналами.

Backend v7 содержит обе модели.

### Реализация A/B-тестирования

```mermaid
flowchart TD
    A[Client Request] --> B[FastAPI]
    B --> C[API Authentication]
    C --> D[POST /predict/ab]
    D --> E[SHA-256 Client ID]
    E --> F[Model A - Logistic Regression]
    E --> G[Model B - Neural Network ONNX]
    F --> H[Prediction Response]
    G --> H
    F --> I[Prometheus Metrics]
    G --> I
```

Распределение клиентов выполняется по SHA-256 хешу идентификатора клиента.

Остаток от деления числового значения хеша на 100 используется для назначения модели:

- значения от 0 до 49 - модель A;
- значения от 50 до 99 - модель B.

Один идентификатор всегда направляется к одной и той же модели.

Основные файлы реализации:

- `src/models/ab_models.py` - загрузка моделей и прогнозирование;
- `src/models/ab_router.py` - распределение клиентов;
- `src/api/main.py` - API для A/B-тестирования;
- `src/api/metrics.py` - метрики;
- `tests/test_ab.py` - автоматические тесты.

Endpoint `/predict/ab` возвращает прогноз, вероятность дефолта и версию модели.

Обычный endpoint `/predict` продолжает использовать нейронную сеть ONNX. Формат ответа не изменился.

Для мониторинга A/B добавлены четыре семейства метрик:

- ab_requests_total;
- ab_predictions_total;
- ab_inference_duration_seconds;
- ab_inference_errors_total.

Идентификаторы клиентов не используются в метках Prometheus.

Backend v7 развернут в Kubernetes.

| Окружение | Backend | Реплики | Frontend |
|---|---|---:|---|
| Staging | v7 | 1 | v5 |
| Production | v7 | 2 | v5 |

Обновление выполнено через Rolling Update.

### Методология A/B-эксперимента

Эксперимент проведен через Staging API на исторической тестовой выборке.

| Параметр | Значение |
|---|---|
| Количество наблюдений | 6000 |
| Целевое распределение | 50/50 |
| Группа A | 3038 |
| Группа B | 2962 |
| Основная метрика | ROC-AUC |
| Порог классификации | 0.5 |
| Уровень значимости | 0.05 |
| Random seed | 42 |
| Bootstrap | 5000 повторений |

Каждое наблюдение направляется только в одну группу. Фактический класс не передается в API.

Запросы выполняются последовательно без автоматических повторных попыток.

Production в эксперименте не участвовал.

Перед основным экспериментом выполнен пробный запуск на 100 наблюдениях. Все запросы завершились успешно.

### Результаты A/B-эксперимента

| Показатель | Модель A | Модель B |
|---|---:|---:|
| Количество запросов | 3038 | 2962 |
| Успешные запросы | 3038 | 2962 |
| Ошибки | 0 | 0 |
| Accuracy | 0.805464 | 0.820054 |
| Precision | 0.639860 | 0.656489 |
| Recall | 0.272727 | 0.393293 |
| F1-score | 0.382445 | 0.491897 |
| ROC-AUC | 0.732013 | 0.772561 |
| Log Loss | 0.457945 | 0.435250 |

Продолжительность эксперимента составила 30.045 секунды.

![Сравнение качества моделей](reports/stage6/figures/ab_quality.png)

![ROC-кривые](reports/stage6/figures/ab_roc_curves.png)

[Агрегированные результаты](reports/stage6/ab/ab_summary.csv)

### Матрицы ошибок

| Показатель | Модель A | Модель B |
|---|---:|---:|
| True Negative | 2264 | 2171 |
| False Positive | 103 | 135 |
| False Negative | 488 | 398 |
| True Positive | 183 | 258 |

![Матрицы ошибок](reports/stage6/figures/ab_confusion_matrices.png)

Модель B обнаруживает большую долю фактических дефолтов, но допускает больше ложноположительных прогнозов относительно числа недефолтных клиентов.

### Проверка баланса A/B-групп

| Тест | Chi-square | p-value |
|---|---:|---:|
| Sample Ratio Mismatch | 0.962667 | 0.326516 |
| Target Balance | 0.003166 | 0.955131 |

Статистически значимых отклонений от соотношения 50/50 не обнаружено.

Доля фактических дефолтов составляет 22.0869% в группе A и 22.1472% в группе B.

Отсутствие значимых различий не гарантирует полного баланса всех признаков.

[Результаты проверки баланса](reports/stage6/ab/ab_balance_tests.csv)

### Статистическое сравнение качества

Для оценки разницы метрик используется независимый Bootstrap с 5000 повторениями.

Направление сравнения: B - A.

| Метрика | Разница | 95% CI | Значимое различие |
|---|---:|---|---|
| ROC-AUC | 0.040548 | [0.008983; 0.071892] | Да |
| Accuracy | 0.014590 | [-0.004950; 0.034934] | Нет |
| Precision | 0.016628 | [-0.054950; 0.089610] | Нет |
| Recall | 0.120565 | [0.068696; 0.169993] | Да |
| F1-score | 0.109452 | [0.053290; 0.163919] | Да |
| Log Loss | -0.022695 | [-0.052475; 0.007481] | Нет |

![Доверительные интервалы](reports/stage6/figures/ab_bootstrap_intervals.png)

![Bootstrap ROC-AUC](reports/stage6/figures/ab_bootstrap_roc_auc.png)

Получено статистически значимое преимущество модели B по основной метрике ROC-AUC.

Абсолютный прирост ROC-AUC составляет 0.040548, относительный прирост - 5.54%.

Recall и F1-score также показывают положительные доверительные интервалы.

Дополнительные метрики рассматриваются как исследовательские, без поправки на множественные сравнения.

[Результаты Bootstrap](reports/stage6/ab/ab_bootstrap_summary.csv)

### Сравнение производительности

| Показатель | Модель A | Модель B |
|---|---:|---:|
| HTTP Mean, ms | 4.460966 | 4.285255 |
| HTTP P50, ms | 4.169458 | 4.021125 |
| HTTP P95, ms | 5.753291 | 5.507114 |
| HTTP P99, ms | 10.023225 | 8.284345 |
| HTTP Max, ms | 27.532083 | 35.785375 |
| Backend Mean, ms | 1.858653 | 1.724267 |
| Error Rate | 0% | 0% |

Среднее время HTTP-запроса модели B меньше на 3.94%.

Среднее время прогнозирования с предобработкой внутри backend меньше на 7.23%.

![Сравнение задержек](reports/stage6/figures/ab_latency.png)

Для статистического сравнения задержек используется Mann-Whitney U и Bootstrap.

Mann-Whitney U: 5132397.

p-value: 3.801649e-21.

| Метрика | Разница B - A, ms | 95% CI | Значимое различие |
|---|---:|---|---|
| Mean | -0.175711 | [-0.251661; -0.100039] | Да |
| P50 | -0.148333 | [-0.188689; -0.110562] | Да |
| P95 | -0.246177 | [-0.480314; -0.061519] | Да |
| P99 | -1.738880 | [-4.781454; 0.936508] | Нет |

![Интервалы задержек](reports/stage6/figures/ab_latency_intervals.png)

![Распределение задержек](reports/stage6/figures/ab_latency_distribution.png)

Статистический анализ задержек является исследовательским, поскольку последовательные запросы могут иметь временную зависимость.

[Статистические результаты задержек](reports/stage6/ab/ab_latency_bootstrap.csv)

### Проверка результатов через Prometheus

Перед основным экспериментом сохранены начальные значения серверных счетчиков.

| Показатель | Модель A | Модель B |
|---|---:|---:|
| Запросы до эксперимента | 61 | 61 |
| Запросы после эксперимента | 3099 | 3023 |
| Новые запросы | 3038 | 2962 |
| Новые прогнозы | 3038 | 2962 |
| Ошибки инференса | 0 | 0 |

Все 6000 запросов подтверждены через Prometheus.

Во время эксперимента контейнер не заменялся и не перезапускался.

Счетчики A/B в Production остались неизменными.

### Выбор основной модели

По результатам эксперимента основной моделью остается модель B - Neural Network ONNX FP32.

Основные причины:

- статистически значимое преимущество по ROC-AUC;
- более высокие Recall и F1-score;
- меньшая наблюдаемая средняя задержка;
- отсутствие ошибок инференса в эксперименте.

Модель A сохраняется как контрольная версия для последующих экспериментов.

Обычный endpoint `/predict` уже использует модель B, поэтому дополнительное переключение Production не требуется.

Результаты эксперимента относятся к исторической тестовой выборке и не доказывают улучшение реальных бизнес-показателей.

### Воспроизведение ML-мониторинга

Все команды выполняются из корневого каталога проекта.

Перед запуском необходимо подготовить основное виртуальное окружение, настроить DVC и получить данные и файлы моделей.

Создание отдельного окружения для Evidently AI:

```bash
python3.13 -m venv .venv-monitoring
.venv-monitoring/bin/python -m pip install -r requirements-monitoring.txt
```

Подготовка эталонных и текущих данных:

```bash
.venv-monitoring/bin/python -m src.monitoring.prepare_reference
.venv-monitoring/bin/python -m src.monitoring.prepare_current
```

Формирование прогнозов в основном окружении:

```bash
.venv/bin/python -m src.monitoring.generate_predictions
```

Формирование отчетов мониторинга:

```bash
.venv-monitoring/bin/python -m src.monitoring.evidently_drift
.venv-monitoring/bin/python -m src.monitoring.prediction_drift
.venv-monitoring/bin/python -m src.monitoring.concept_drift
.venv-monitoring/bin/python -m src.monitoring.model_performance
```

Результаты сохраняются в каталоге `data/monitoring/reports/`.

Развертывание мониторинга в предварительно подготовленном Minikube:

```bash
bash k8s/monitoring/install.sh
```

После повторного формирования отчетов необходимо обновить ML Exporter:

```bash
bash k8s/monitoring/ml-exporter/install.sh
```

Exporter загружает отчеты при запуске. Автоматическое обновление отчетов на данном этапе не реализовано.

### Проверка ML-мониторинга

Для доступа к Prometheus и Grafana необходимо выполнить port-forward в отдельных терминалах:

```bash
kubectl port-forward -n monitoring svc/prometheus-server 9090:80
```

```bash
kubectl port-forward -n monitoring svc/grafana 3000:80
```

Проверка метрик и дашбордов:

```bash
.venv/bin/python k8s/monitoring/prometheus/verify_metrics.py
.venv/bin/python k8s/monitoring/grafana/verify_grafana.py
.venv/bin/python k8s/monitoring/ml-exporter/verify_metrics.py
.venv/bin/python k8s/monitoring/grafana/verify_ml_dashboard.py
```

### Воспроизведение A/B-эксперимента

Необходимо предварительно собрать backend v7, загрузить образ в Minikube и развернуть приложение в Staging.

Проверка развертывания:

```bash
kubectl rollout status deployment/credit-scoring-backend -n credit-scoring-staging
```

В отдельном терминале необходимо запустить:

```bash
kubectl port-forward -n credit-scoring-staging svc/credit-scoring-backend 18080:8000
```

Активация основного окружения:

```bash
source .venv/bin/activate
```

Пробный эксперимент:

```bash
python -m src.monitoring.ab_experiment --limit 100
```

Перед основным экспериментом сохраняются начальные значения серверных счетчиков:

```bash
kubectl exec -n credit-scoring-staging deployment/credit-scoring-backend -- python -c 'from urllib.request import urlopen; print(urlopen("http://127.0.0.1:8001/metrics").read().decode())' > data/monitoring/ab/metrics_before.txt
```

Основной эксперимент:

```bash
python -m src.monitoring.ab_experiment --limit 6000
```

Сохранение конечных значений счетчиков:

```bash
kubectl exec -n credit-scoring-staging deployment/credit-scoring-backend -- python -c 'from urllib.request import urlopen; print(urlopen("http://127.0.0.1:8001/metrics").read().decode())' > data/monitoring/ab/metrics_after.txt
```

Расчет метрик и статистическое сравнение:

```bash
python -m src.monitoring.ab_analysis
python -m src.monitoring.ab_balance
python -m src.monitoring.ab_bootstrap
python -m src.monitoring.ab_latency_test
```

Скрипт эксперимента получает API-ключ из окружения Staging Backend. Ключ не выводится в терминал и не сохраняется в результатах.

Во время эксперимента дополнительные запросы к A/B API не выполняются. Контейнер backend не должен перезапускаться.

Результаты сохраняются в `data/monitoring/ab/`.

### Структура итоговых отчетов

```text
reports/stage6/
    drift/
        concept_drift_summary.csv
        data_drift_summary.csv
        model_performance_summary.csv
        prediction_drift_summary.csv
    ab/
        ab_balance_tests.csv
        ab_bootstrap_summary.csv
        ab_confusion_matrix.csv
        ab_group_balance.csv
        ab_latency_bootstrap.csv
        ab_latency_test.csv
        ab_server_metrics.csv
        ab_summary.csv
    figures/
        ab_bootstrap_intervals.png
        ab_bootstrap_roc_auc.png
        ab_confusion_matrices.png
        ab_latency.png
        ab_latency_distribution.png
        ab_latency_intervals.png
        ab_quality.png
        ab_roc_curves.png
```

В репозитории сохранены 12 агрегированных CSV-отчетов и 8 графиков.

[Все итоговые отчеты этапа 6](reports/stage6/)

Индивидуальные записи клиентов, исходные прогнозы, выборки Bootstrap, снимки серверных счетчиков и полные HTML-отчеты остаются локальными.

### Результаты тестирования этапа 6

| Проверка | Результат |
|---|---|
| Pytest | 30 из 30 |
| Ruff | PASS |
| DVC | Актуален |
| Docker A/B Requests | 40 из 40 |
| Kubernetes A/B Smoke Requests | 60 из 60 |
| Пробный A/B-эксперимент | 100 из 100 |
| Основной A/B-эксперимент | 6000 из 6000 |
| Ошибки инференса в эксперименте | 0 |
| Перезапуски backend в эксперименте | 0 |
| Реплики Staging Backend | 1 из 1 |
| Реплики Production Backend | 2 из 2 |
| Prometheus Targets | 13 из 13 |
| ML Metrics | 51 временной ряд |
| ML PromQL Tests | 18 из 18 |
| Grafana PromQL Tests | 6 из 6 |
| ML Dashboard Tests | 126 из 126 |
| Grafana Alert Rules | 14 |
| Network Policies | PASS |
| Bootstrap качества | 5000 повторений |
| Bootstrap задержек | 5000 повторений |

Security Gate для backend v7 и ML Monitoring Exporter v2 пройден.

При сканировании каждого образа обнаружены 53 уязвимости уровня HIGH, для которых на момент проверки отсутствовали исправления. Уязвимости уровня CRITICAL не обнаружены.

Security Gate проверяет наличие исправимых уязвимостей уровней HIGH и CRITICAL.

### Ограничения реализации этапа 6

- Data Drift и Concept Drift моделируются искусственно.
- Мониторинг не подключен к реальному потоку клиентских данных.
- Concept Drift оценивается экспериментальным индикатором изменения качества модели и не является универсальным тестом.
- Для оценки деградации качества необходимы фактические значения целевой переменной.
- Отчеты Evidently формируются локально и обновляются вручную.
- ML Exporter публикует результаты последнего сформированного отчета.
- A/B-эксперимент проводится на ранее использовавшейся исторической тестовой выборке.
- Распределение клиентов основано на детерминированном хешировании ID.
- Для реального эксперимента необходим доверенный идентификатор клиента, формируемый на стороне сервера.
- Проверка баланса долей дефолта не гарантирует полного баланса остальных признаков.
- Дополнительные статистические сравнения выполнены без поправки на множественность.
- Последовательные HTTP-запросы могут иметь временную зависимость.
- Результаты задержек не являются гарантией производительности под реальной нагрузкой.
- Временные ошибки подключения после Rolling Update устранялись повторными проверками.
- Внешние каналы уведомлений Grafana не настроены.
- Полностью автоматизированное обновление отчетов будет рассмотрено на этапе автоматизации переобучения.
- Seldon Core и Shadow Testing не реализованы, поскольку относятся к дополнительным требованиям задания.
- Эксперимент не подтверждает экономический эффект модели в реальном кредитном скоринге.

### Итоговые результаты этапа 6

Реализован мониторинг изменения распределений данных, распределений прогнозов и качества модели.

Подготовлены отчеты Evidently AI, отдельный Prometheus Exporter, Grafana Dashboard и шесть правил ML Alerting.

Реализован механизм A/B-тестирования логистической регрессии и нейронной сети ONNX через FastAPI.

Проведен эксперимент на 6000 наблюдениях. Все запросы выполнены без ошибок.

Статистическое сравнение показало преимущество нейронной сети по основной метрике ROC-AUC.

Модель B сохраняется в качестве основной модели, а модель A используется как контрольная версия.

Следующий этап проекта посвящен автоматизации переобучения модели с использованием Apache Airflow.

## Этап 7. Пайплайн переобучения и автоматизация

На данном этапе реализован автоматизированный пайплайн
переобучения модели кредитного скоринга с использованием
Apache Airflow и MLflow.

Пайплайн проверяет новые данные, обнаруживает дрифт,
оценивает качество текущей модели, обучает кандидата
и регистрирует модель при выполнении критериев качества.

### Архитектура пайплайна

```mermaid
flowchart TD
    A[Airflow Scheduler] --> B[Snapshot Data]
    B --> C[Check New Data]
    B --> D[Check Monitoring]
    C --> E[Decide Retraining]
    D --> E
    E --> F{Retraining Required}
    F -->|No| G[Skip Retraining]
    F -->|Yes| H[Accumulate Data]
    H --> I[Prepare Data]
    I --> J[Train Candidate]
    J --> K[Export Candidate ONNX]
    K --> L[Validate Candidate]
    L --> M{Quality Gate}
    M -->|Passed| N[Candidate Accepted]
    M -->|Rejected| O[Candidate Rejected]
    N --> P[Register Candidate MLflow]
    P --> Q[Update State]
    O --> Q
```

DAG содержит 16 задач и два условных ветвления.

При отсутствии условий переобучения обучение пропускается.
Отклонение кандидата по критериям качества не считается
ошибкой выполнения DAG.

### Используемые инструменты

| Компонент | Назначение |
|---|---|
| Apache Airflow 3.4.0 | Оркестрация пайплайна |
| PyTorch | Обучение нейронной сети |
| Evidently AI | Обнаружение Data Drift |
| scikit-learn | Подготовка данных и оценка качества |
| ONNX | Экспорт модели |
| ONNX Runtime | Проверка инференса |
| MLflow Tracking | Сохранение параметров и метрик |
| MLflow Model Registry | Управление версиями моделей |
| SQLite | Локальное хранение метаданных MLflow |
| SHA-256 | Проверка целостности и идентификация артефактов |
| Pytest | Автоматическое тестирование |
| GitHub Actions | Интеграция в CI/CD |

Airflow работает в отдельном виртуальном окружении
`.venv-airflow`.

Для обучения используются зависимости основного окружения
`.venv`, а для анализа дрифта используется
`.venv-monitoring`.

### Конфигурация Apache Airflow

| Параметр | Значение |
|---|---|
| DAG ID | credit_scoring_retraining |
| Executor | LocalExecutor |
| Schedule | 0 3 * * * |
| Время запуска | 03:00 UTC ежедневно |
| Catchup | False |
| Max Active Runs | 1 |
| Max Active Tasks | 1 |
| Retries | 0 |
| Execution Timeout | 10 минут на задачу |
| AIRFLOW_HOME | .airflow |
| Web Interface | http://127.0.0.1:8085 |

Последовательное выполнение задач и ограничение
одновременных запусков снижают риск конфликтов
при изменении состояния пайплайна.

Для каждого запуска создается отдельный каталог:

```text
data/retraining/runs/<sha256_run_id>/
```

Имя каталога формируется из SHA-256 идентификатора запуска.

### Триггеры переобучения

Реализованы два основных триггера:

- поступление новых обучающих данных;
- обнаружение дрифта или деградации качества модели.

| Условие | Критерий |
|---|---|
| New Data | Новые данные прошли проверку |
| Data Drift | Доля изменившихся признаков не менее 0.5 |
| Performance Decay | Снижение ROC-AUC более чем на 0.05 |
| Concept Drift Suspected | Индикатор возможного изменения зависимости признаков от целевой переменной |

Итоговое решение принимается по логическому условию OR.

Если срабатывают оба триггера, выполняется одно
переобучение с сохранением всех причин запуска.

При отсутствии новых данных и дрифта пайплайн
завершается без обучения новой модели.

Проверено переобучение по каждому основному триггеру,
а также при их одновременном срабатывании.

### Проверка и накопление данных

Новые данные проверяются через Pandera.
Проверяется набор столбцов, отсутствие пропусков,
некорректных числовых значений и повторяющихся ID.

Идентификаторы новых наблюдений не должны пересекаться
с исходными обучающей и тестовой выборками.

Минимальный размер нового пакета не установлен.
Переобучение инициируется при поступлении непустого
пакета данных, прошедшего валидацию.

Максимальный допустимый возраст отчетов мониторинга
составляет 24 часа.

Дополнительно проверяются контрольные суммы текущих
и эталонных данных, основной ONNX-модели
и препроцессора.

Идентификатор события дрифта формируется на основе
SHA-256 контрольных сумм этих компонентов.

История обработанных данных и событий хранится
в файле `data/retraining/registry/state.json`.

В начале выполнения DAG создаются снимки входных данных.

Для проверки целостности используются контрольные
суммы SHA-256.

Проверяется соответствие отчетов проверки сохраненным
снимкам данных.

Реализованы проверки структуры CSV, повторяющихся
идентификаторов и повторной обработки входных данных.

За время тестирования обработаны четыре пакета,
содержащие в сумме 2000 новых наблюдений.

Также обработано пять событий дрифта.

### Подготовка обучающей выборки

Исходная обучающая выборка из 24000 наблюдений
разделяется на обучающую и валидационную части
в отношении 80/20.

Используются стратификация по целевой переменной
и random_state=42.

Контрольная тестовая выборка сохраняется отдельно.

| Выборка | До накопления данных | После накопления |
|---|---:|---:|
| Train | 19200 | 21200 |
| Validation | 4800 | 4800 |
| Test | 6000 | 6000 |
| Всего | 30000 | 32000 |

Новые обучающие наблюдения добавляются
к обучающей части выборки.

### Обучение модели-кандидата

Для переобучения используется нейронная сеть PyTorch.

| Параметр | Значение |
|---|---|
| Optimizer | Adam |
| Epochs | 200 |
| Learning Rate | 0.001 |
| PyTorch Seed | 42 |
| NumPy Seed | 42 |

Модель-кандидат и препроцессор сохраняются
в каталоге текущего запуска.

Исходные файлы основной модели не заменяются.

### Экспорт модели в ONNX

После обучения кандидат экспортируется в ONNX.

| Параметр | Значение |
|---|---|
| ONNX Opset | 18 |
| Absolute Tolerance | 1e-5 |
| Relative Tolerance | 1e-5 |

Проверяется совпадение результатов PyTorch и ONNX
при пакетном и одиночном инференсе.

Для сравнения используется numpy.allclose.

Если конвертация не проходит проверку,
дальнейший допуск кандидата прекращается.

### Quality Gate

Основная модель и кандидат проверяются
на одинаковой контрольной выборке.

Дополнительно проверяются:

- количество прогнозов;
- отсутствие некорректных числовых значений;
- принадлежность вероятностей диапазону от 0 до 1;
- результаты конвертации ONNX.

Для допуска кандидата используются четыре условия.

| Критерий | Порог |
|---|---:|
| Минимальный ROC-AUC | 0.75 |
| Максимальное снижение ROC-AUC | 0.01 |
| Максимальное снижение F1-score | 0.02 |
| Максимальное снижение Recall | 0.02 |

Кандидат принимается только при выполнении
всех четырех условий.

Результаты сравнения сохраняются в файлах
`quality_gate.json` и `model_comparison.csv`.

При отклонении кандидата новая версия модели
не регистрируется.

### Управление версиями моделей в MLflow

В MLflow Model Registry используется зарегистрированная
модель `Credit_Scoring_NN`.

Для управления моделями используются алиасы:

- champion - текущая основная модель;
- challenger - зарегистрированный кандидат.

Для файлов моделей вычисляются контрольные суммы SHA-256.

Повторная регистрация идентичной модели предотвращается
проверкой model_hash.

Метрики основной модели и кандидата сохраняются
в MLflow Tracking.

Регистрация кандидата не приводит к автоматическому
обновлению модели в Production.

### Результаты запусков Airflow

Тестирование выполнялось с 30 ноября по 1 декабря 2026 года.

| Показатель | Значение |
|---|---:|
| Всего запусков | 20 |
| Успешные запуски | 16 |
| Неуспешные запуски | 4 |
| Ожидаемые тестовые отказы | 3 |
| Непредвиденные ошибки разработки | 1 |
| Запуски с ожидаемым результатом | 19 |
| Success Rate | 80% |
| Expected Result Rate | 95% |
| Успешные запуски по расписанию | 2 |

Три неуспешных запуска были специально вызваны
для проверки обработки ошибок.

Одна ошибка разработки была связана с недоступной
шаблонной переменной ts_nodash_with_tz.

Ошибка исправлена путем формирования каталога
запуска на основе SHA-256 идентификатора DAG Run.

[История запусков Airflow](reports/stage7/airflow_runs.csv)

### Результаты переобучения

| Показатель | Значение |
|---|---:|
| Завершенные переобучения | 8 |
| Принятые кандидаты | 7 |
| Отклоненные кандидаты | 1 |
| Зарегистрированные версии моделей | 5 |
| MLflow Tracking Runs | 8 |
| Проверенные версии моделей | 5 |
| Проверенные прогнозы | 30000 |
| Дублирующиеся версии | 0 |

Количество принятых кандидатов больше количества
новых зарегистрированных версий.

При получении идентичной модели используется
существующая версия в MLflow Registry.

[История переобучения](reports/stage7/retraining_history.csv)

### Качество зарегистрированных моделей

| Версия | ROC-AUC | Accuracy | F1-score | Alias |
|---|---:|---:|---:|---|
| 1 | 0.763551 | 0.814333 | 0.466986 | champion |
| 2 | 0.765065 | 0.814833 | 0.468675 | |
| 3 | 0.765143 | 0.815667 | 0.469290 | |
| 4 | 0.764949 | 0.815333 | 0.469349 | |
| 5 | 0.765402 | 0.815000 | 0.469914 | challenger |

Все пять зарегистрированных версий имеют статус READY.

[Версии моделей MLflow](reports/stage7/model_versions.csv)

### Сравнение Champion и Challenger

| Метрика | Champion v1 | Challenger v5 |
|---|---:|---:|
| ROC-AUC | 0.763551 | 0.765402 |
| Accuracy | 0.814333 | 0.815000 |
| Precision | 0.639581 | 0.641460 |
| Recall | 0.367747 | 0.370761 |
| F1-score | 0.466986 | 0.469914 |
| Log Loss | 0.440517 | 0.440075 |

Абсолютный прирост ROC-AUC составляет 0.001852,
относительный прирост составляет около 0.243%.

Абсолютный прирост F1-score составляет 0.002928.

Новый кандидат показывает небольшое улучшение
по всем представленным метрикам.

Статистическая значимость улучшения не проверялась.

Основной моделью остается Champion v1.
Версия v5 зарегистрирована как Challenger
для последующего тестирования.

### Проверка отказоустойчивости

Проверены пять сценариев через Airflow DAG
и два сценария на уровне отдельных скриптов.

| Сценарий | Ожидаемое поведение | Результат |
|---|---|---|
| Invalid Schema | Остановка обработки некорректного CSV | PASS |
| Duplicate ID | Остановка обработки повторяющихся ID | PASS |
| Quality Rejection | Отклонение кандидата без регистрации | PASS |
| Registration Failure | Остановка при ошибке регистрации | PASS |
| Registration Recovery | Повторная обработка события | PASS |
| Corrupted Batch | Блокировка поврежденных данных | PASS |
| Corrupted Batch Recovery | Восстановление накопленных данных | PASS |

Все семь сценариев завершились ожидаемым результатом.

Для проверки отклонения кандидата временно использовался
тестовый порог ROC-AUC, равный 1.0.

При проверке восстановления после ошибки регистрации
подтверждено повторное использование идентификатора
события.

Событие было обработано однократно.
Дублирующая версия модели не создана.

Ошибка регистрации моделировалась до записи в MLflow.
Восстановление после частично выполненной регистрации
отдельно не проверялось.

[Тесты отказоустойчивости](reports/stage7/resilience_tests.csv)

[Сводный отчет отказоустойчивости](reports/stage7/resilience_summary.json)

### Интеграция в CI/CD

В существующий GitHub Actions workflow добавлен
отдельный job Test Airflow DAG.

Для тестирования используется Python 3.13,
Apache Airflow 3.4.0 и pytest 9.2.0.

Зависимости Airflow устанавливаются с использованием
официального constraints-файла.

Airflow DAG включен в проверку безопасности Bandit.

Security scanning выполняется после успешного
завершения тестирования приложения и Airflow DAG.

Успешный запуск CI/CD:

- Run ID: 46947871881;
- Branch: mlops-production;
- Commit: 9974c92;
- Date: 2 декабря 2026 года;
- Conclusion: success.

| Job | Результат |
|---|---|
| Build Docker images | PASS |
| Test Airflow DAG | PASS |
| Test application | PASS |
| Security scanning | PASS |
| Deploy to Kubernetes | PASS |

Все пять jobs завершены успешно.

Проверены сборка образов, тестирование приложения,
проверка DAG, безопасность, развертывание Staging
и Production, сетевые политики и мониторинг.

Развертывание в CI/CD выполняется во временном
Kubernetes-кластере.

[Успешный запуск GitHub Actions](https://github.com/030201ruslan-sudo/credit-scoring-model/actions/runs/46947871881)

### Основные файлы реализации

```text
airflow/
    dags/
        credit_scoring_retraining.py
    tests/
        test_retraining_dag.py
    start.sh

src/retraining/
    accumulate_data.py
    check_drift.py
    check_drift_trigger.py
    check_new_data.py
    check_performance.py
    decide_retraining.py
    export_candidate.py
    generate_new_data.py
    prepare_data.py
    register_candidate.py
    register_champion.py
    snapshot_data.py
    train_candidate.py
    update_state.py
    validate_candidate.py

tests/
    test_retraining.py

requirements-airflow.txt
```

### Запуск Apache Airflow

Все команды выполняются из корневого каталога проекта.

Перед запуском необходимо подготовить основное
окружение проекта и окружение мониторинга,
получить данные и модели через DVC.

Создание отдельного окружения Airflow:

```bash
python3.13 -m venv .venv-airflow
```

Установка зависимостей:

```bash
.venv-airflow/bin/python -m pip install \
    -r requirements-airflow.txt \
    --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.4.0/constraints-3.13.txt
```

Проверка зависимостей:

```bash
.venv-airflow/bin/python -m pip check
```

Запуск Airflow:

```bash
bash airflow/start.sh
```

Веб-интерфейс доступен по адресу:

http://127.0.0.1:8085

Для запуска пайплайна используется DAG
`credit_scoring_retraining`.

DAG можно запустить вручную через веб-интерфейс
или использовать ежедневное расписание.

### Автоматическое тестирование

Тестирование основного приложения выполняется
в основном виртуальном окружении:

```bash
.venv/bin/python -m pytest tests/ -v
```

Для проверки Airflow используются отдельные тесты.

Установка pytest в окружение Airflow:

```bash
.venv-airflow/bin/python -m pip install pytest==9.2.0
```

Запуск тестов DAG с отдельным каталогом Airflow:

```bash
AIRFLOW_HOME="$(mktemp -d)" \
AIRFLOW__CORE__LOAD_EXAMPLES=False \
AIRFLOW__CORE__EXECUTOR=LocalExecutor \
.venv-airflow/bin/python -m pytest airflow/tests/ -v
```

### Структура итоговых отчетов

```text
reports/stage7/
    airflow_runs.csv
    model_versions.csv
    pipeline_summary.json
    resilience_summary.json
    resilience_tests.csv
    retraining_history.csv
```

В Git сохранены шесть агрегированных отчетов.

[Все итоговые отчеты этапа 7](reports/stage7/)

[Сводный отчет пайплайна](reports/stage7/pipeline_summary.json)

### Результаты тестирования этапа 7

| Проверка | Результат |
|---|---|
| Локальные автоматические тесты | 54 из 54 |
| Airflow DAG Tasks | 16 |
| Успешные запуски по расписанию | 2 |
| Обработка новых пакетов данных | 4 из 4 |
| Накопленные наблюдения | 2000 |
| Обработанные события дрифта | 5 |
| Завершенные переобучения | 8 |
| Принятые кандидаты | 7 |
| Отклоненные кандидаты | 1 |
| Проверенные версии MLflow | 5 из 5 |
| Проверенные прогнозы | 30000 |
| Дублирующиеся версии | 0 |
| Сценарии отказоустойчивости | 7 из 7 |
| Actionlint | PASS |
| GitHub Actions Jobs | 5 из 5 |

На момент формирования итогового отчета
Airflow Metadatabase, Scheduler, Triggerer
и DAG Processor имели статус healthy.

Работоспособность MLflow также подтверждена.

### Ограничения реализации этапа 7

- Airflow и MLflow проверены в локальном окружении.
- Высокая доступность компонентов не проверялась.
- Новые данные и события дрифта моделируются в рамках учебного проекта.
- Подключение к реальному потоку клиентских данных не реализовано.
- Пороговые значения выбраны для учебного проекта.
- Для оценки деградации качества необходима целевая переменная.
- Concept Drift Suspected является экспериментальным индикатором.
- Автоматические повторные попытки задач отключены.
- Проверено два успешных запуска по расписанию.
- Долгосрочная надежность расписания не оценивалась.
- Статистическая значимость улучшения кандидата не проверялась.
- Контрольная выборка повторно используется для оценки кандидатов.
- Для окончательной оценки новой модели необходима независимая выборка.
- Отказ регистрации моделировался до записи в MLflow.
- Восстановление после частичной регистрации не проверялось.
- Повреждение данных проверялось на изолированной копии.
- Автоматическая замена Champion в Production не реализована.
- CI/CD проверяет DAG автоматическими тестами, а не повторяет все локальные эксперименты переобучения.
- Развертывание Airflow в постоянной облачной инфраструктуре не проверялось.

### Итоговые результаты этапа 7

Реализован автоматизированный пайплайн переобучения
модели кредитного скоринга на Apache Airflow.

Настроено ежедневное выполнение DAG, проверка новых
данных, обнаружение дрифта и деградации качества модели.

Реализованы обучение модели-кандидата, экспорт в ONNX,
проверка качества и регистрация в MLflow Model Registry.

Подтверждена работоспособность обоих основных триггеров
и их совместного срабатывания.

Проведено восемь завершенных переобучений.
Зарегистрировано пять уникальных версий модели.

Все семь сценариев проверки отказоустойчивости пройдены.

Airflow интегрирован в существующий CI/CD.
Все пять jobs GitHub Actions успешно завершены.

Основной моделью остается Champion v1.
Challenger v5 зарегистрирован для дальнейшей оценки.
