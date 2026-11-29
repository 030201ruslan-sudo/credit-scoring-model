
# Incident Runbook

## Назначение

Инструкция по диагностике и устранению инцидентов в системе кредитного скоринга.

Мониторинг реализован с помощью Prometheus, Grafana, Loki и Alloy.

## Компоненты системы

| Компонент | Назначение |
|---|---|
| Prometheus | Сбор метрик приложения и инфраструктуры |
| Grafana | Визуализация метрик, логов и управление алертами |
| Loki | Централизованное хранение логов |
| Alloy | Сбор и фильтрация логов Kubernetes |
| Kube State Metrics | Метрики объектов Kubernetes |
| Node Exporter | Метрики ресурсов узла |

## Окружения

- Production: namespace `credit-scoring`.
- Staging: namespace `credit-scoring-staging`.
- Monitoring: namespace `monitoring`.

Production использует две реплики backend, staging использует одну реплику.

## Интерфейсы мониторинга

При активном пробросе портов:

- Prometheus: http://127.0.0.1:9090
- Grafana: http://127.0.0.1:3000
- Grafana Alerting: http://127.0.0.1:3000/alerting/list
- Loki: http://127.0.0.1:3100

Дашборды Grafana:

- Application and ML Monitoring
- Kubernetes Infrastructure
- Application Logs

## Уровни важности

| Уровень | Описание |
|---|---|
| critical | Инцидент требует незамедлительной диагностики |
| warning | Необходимо проверить состояние системы |

## Общий порядок реагирования

1. Проверить активные алерты в Grafana.
2. Определить окружение и компонент, в котором возникла проблема.
3. Проверить состояние Pod и последние события Kubernetes.
4. Изучить метрики и логи приложения.
5. Определить причину инцидента.
6. Выполнить необходимые действия для восстановления.
7. Запустить smoke tests.
8. Убедиться, что алерт вернулся в нормальное состояние.
9. Зафиксировать причину инцидента и принятые меры.

## Первичная диагностика

Проверяем контекст Kubernetes:

```bash
kubectl config current-context
```

Проверяем состояние приложения:

```bash
kubectl get pods -n credit-scoring
kubectl get pods -n credit-scoring-staging
kubectl get pods -n monitoring
```

Проверяем события:

```bash
kubectl get events -n credit-scoring --sort-by=.lastTimestamp
kubectl get events -n credit-scoring-staging --sort-by=.lastTimestamp
```

Проверяем ресурсы:

```bash
kubectl top nodes
kubectl top pods -n credit-scoring
kubectl top pods -n credit-scoring-staging
kubectl top pods -n monitoring
```

## Правила алертов

| Алерт | Условие | Длительность | Важность |
|---|---|---|---|
| BackendUnavailable | Доступных реплик меньше желаемого количества | 1 мин | critical |
| HighHTTPErrorRate | Доля HTTP 5xx выше 5% | 2 мин | critical |
| HighPredictionLatency | P95 задержки прогнозирования выше 500 мс | 2 мин | warning |
| ModelInferenceErrors | Ошибки инференса за последние 5 минут | 1 мин | critical |
| HighCPUUsage | Загрузка CPU выше 80% | 5 мин | warning |
| HighMemoryUsage | Использование RAM выше 85% | 5 мин | warning |
| ApplicationErrorLogs | Записи ERROR за последние 5 минут | 1 мин | warning |
| BackendHTTP5xxLogs | Записи HTTP 5xx за последние 5 минут | 1 мин | critical |

Интервал вычисления правил составляет 30 секунд.

## BackendUnavailable

Возможные причины:

- Ошибка запуска контейнера.
- Недоступность readiness probe.
- Ошибка загрузки модели.
- Недостаток ресурсов.
- Ошибка при обновлении приложения.

Диагностика:

```bash
kubectl get deployment credit-scoring-backend -n credit-scoring
kubectl get pods -n credit-scoring
kubectl describe pods -n credit-scoring -l app=credit-scoring-backend
kubectl logs -n credit-scoring deployment/credit-scoring-backend --tail=100
```

Проверить количество доступных реплик, состояние контейнеров и результаты health checks.

Если проблема возникла после обновления, изучить историю развертываний:

```bash
kubectl rollout history deployment/credit-scoring-backend -n credit-scoring
```

При подтвержденной необходимости выполнить откат к предыдущей исправной версии:

```bash
kubectl rollout undo deployment/credit-scoring-backend -n credit-scoring
kubectl rollout status deployment/credit-scoring-backend -n credit-scoring
```

После отката проверить соответствие версии приложения конфигурации в Git.

## HighHTTPErrorRate и BackendHTTP5xxLogs

Возможные причины:

- Внутренняя ошибка backend.
- Ошибка обработки входных данных.
- Ошибка выполнения модели.
- Недостаток ресурсов.

Проверить HTTP-метрики в Grafana и журнал backend.

Запрос LogQL:

```logql
{job="credit-scoring", container="backend"} |~ `HTTP/1[.]1.* 5[0-9]{2}`
```

Определить причину ошибки по логам, проверить доступность модели и выполнить smoke tests.

Ответы HTTP 401 при проверке неправильного API-ключа являются ожидаемыми и не относятся к серверным ошибкам HTTP 5xx.

## HighPredictionLatency

Возможные причины:

- Высокая нагрузка на backend.
- Недостаток CPU или RAM.
- Изменение модели.
- Увеличение времени предобработки данных.

Проверить P95 задержки запросов, время инференса модели и количество активных запросов.

```bash
kubectl top pods -n credit-scoring
kubectl top nodes
```

При необходимости провести нагрузочное тестирование в staging.

Изменение ресурсов и количества реплик выполнять после проверки доступных ресурсов кластера.

## ModelInferenceErrors

Возможные причины:

- Ошибка ONNX Runtime.
- Несовместимость модели и входных данных.
- Ошибка предобработки данных.
- Некорректная версия модели.

Проверить логи backend, версию Docker-образа и результаты smoke tests.

При подтвержденной проблеме новой версии модели восстановить предыдущую исправную версию.

Проверить соответствие модели и артефактов предобработки.

## HighCPUUsage

Проверить нагрузку на узел и отдельные контейнеры:

```bash
kubectl top nodes
kubectl top pods -A
```

Определить наиболее ресурсоемкий компонент.

При необходимости пересмотреть CPU requests и limits, количество реплик и конфигурацию модели.

Не увеличивать количество реплик без проверки доступных ресурсов узла.

## HighMemoryUsage

Проверить потребление памяти:

```bash
kubectl top nodes
kubectl top pods -A
```

Проверить события Kubernetes на наличие OOMKilled и перезапусков контейнеров.

Определить причину роста потребления памяти. При необходимости пересмотреть memory requests и limits.

## ApplicationErrorLogs

Открыть дашборд Application Logs или Grafana Explore.

Запрос LogQL:

```logql
{job="credit-scoring"} |~ `(?i)\bERROR\b`
```

Определить окружение, Pod, компонент и время возникновения ошибки.

Проверить связанные метрики приложения.

При необходимости проверить исходные логи:

```bash
kubectl logs -n credit-scoring deployment/credit-scoring-backend --tail=100
kubectl logs -n credit-scoring deployment/credit-scoring-frontend --tail=100
```

Записи с текстом Synthetic alert test относятся к контролируемому тестированию системы алертов.

## Недоступность системы мониторинга

Проверить компоненты:

```bash
kubectl get pods -n monitoring
kubectl get pvc -n monitoring
kubectl get services -n monitoring
helm list -n monitoring
```

Проверить журналы:

```bash
kubectl logs -n monitoring deployment/prometheus-server -c prometheus-server --tail=100
kubectl logs -n monitoring deployment/grafana --tail=100
kubectl logs -n monitoring deployment/alloy --tail=100
kubectl logs -n monitoring loki-0 --tail=100
```

Проверить состояние постоянных хранилищ.

Не удалять PVC для устранения ошибок без резервного копирования данных.

## Проверка после восстановления

Запустить smoke tests:

```bash
bash k8s/ci/smoke-test.sh credit-scoring
bash k8s/ci/smoke-test.sh credit-scoring-staging
```

При активном пробросе портов выполнить проверки мониторинга:

```bash
python k8s/monitoring/prometheus/verify_metrics.py
python k8s/monitoring/grafana/verify_grafana.py
python k8s/monitoring/grafana/verify_loki_datasource.py
python k8s/monitoring/loki/verify_application_logs.py
```

Проверить возвращение алертов в состояние Normal.

Для проверки прикладных логов необходимо наличие событий приложения за проверяемый период.

## Результаты тестирования алертов

Тестирование выполнено 28 ноября 2026 года в локальном кластере Minikube.

### ApplicationErrorLogs

В журнал backend staging добавлена искусственная запись ERROR.

| Событие | Результат |
|---|---|
| Доставка записи в Loki | Успешно |
| Переход в Pending | 23:37:41 |
| Переход в Firing | 23:38:01 |
| Возвращение в Normal | Подтверждено отдельной проверкой |
| Smoke tests staging | Пройдены |

Приложение продолжало работать во время тестирования.

### BackendUnavailable

В staging временно изменены readiness probe и стратегия развертывания backend.

| Событие | Время |
|---|---|
| Переход в Pending | 23:45:03 |
| Переход в Firing | 23:46:03 |
| Возвращение в Normal | 23:46:34 |

После тестирования исходная конфигурация backend восстановлена.

Smoke tests production и staging успешно пройдены.

Production во время эксперимента не изменялся.

Время указано по локальным часам терминала.

## Шаблон отчета об инциденте

- Дата и время:
- Название алерта:
- Окружение:
- Компонент:
- Уровень важности:
- Описание проблемы:
- Причина:
- Выполненные действия:
- Результаты проверки:
- Время восстановления:
- Меры по предотвращению повторения:

## Ограничения

- Мониторинг развернут в локальном кластере Minikube.
- Внешние каналы доставки уведомлений не настроены.
- Срабатывание алертов проверяется через Grafana.
- Пороговые значения выбраны для учебного проекта.
- Фильтрация логов по ключевым словам не гарантирует обнаружение всех конфиденциальных данных.
- Loki не использует собственную аутентификацию. Сетевой доступ ограничен через NetworkPolicy.
- Проверены жизненные циклы двух правил из восьми. Остальные правила успешно зарегистрированы и выполняют вычисления.
- Высокая доступность системы мониторинга в облачной инфраструктуре не проверялась.

## Инциденты ML-мониторинга

Правила ML-мониторинга находятся в группе Credit Scoring ML Alerts.

Все правила имеют метку environment=experiment.

Срабатывание алертов дрифта в текущих экспериментах
не является инцидентом production-модели.

### MLDataDriftDetected

Severity: warning.

Условие: ml_data_drift_detected > 0.5 в течение 1 минуты.

Data Drift определяется при изменении распределений
не менее 50% признаков.

Порядок действий:

1. Открыть дашборд ML Quality and Drift Monitoring.
2. Определить сценарий и количество изменившихся признаков.
3. Изучить HTML-отчет Evidently Data Drift.
4. Проверить качество модели на текущих данных.
5. При реальном дрифте проверить источник данных и необходимость переобучения.

В эксперименте data_drift изменилось 14 из 23 признаков.
Срабатывание алерта ожидаемо.

### MLPredictionDriftDetected

Severity: warning.

Условие: ml_prediction_drift_detected > 0.5 в течение 1 минуты.

Порядок действий:

1. Проверить распределение прогнозов и вероятностей.
2. Сравнить значения Prediction Drift Score с порогами.
3. Изучить HTML-отчет Prediction Drift.
4. Проверить изменения входных данных и качества модели.

В текущих трех экспериментах Prediction Drift не обнаружен.

### MLConceptDriftDetected

Severity: critical.

Условие: ml_concept_drift_detected > 0.5 в течение 1 минуты.

Порядок действий:

1. Проверить наличие фактических значений целевой переменной.
2. Сравнить ROC-AUC на исходных и текущих данных.
3. Изучить результаты теста Мак-Немара.
4. Проверить изменение зависимости между признаками и целевой переменной.
5. При подтвержденном реальном дрифте рассмотреть переобучение модели.

В учебном эксперименте целевая переменная перемешивается.
ROC-AUC снизился с 0.7636 до 0.5021.

Используемый статистический тест является частью
экспериментальной диагностики, а не универсальным доказательством
наличия Concept Drift.

### MLPerformanceDecay

Severity: critical.

Условие: ml_model_performance_decay > 0.5 в течение 1 минуты.

Деградация определяется при снижении ROC-AUC более чем на 0.05
относительно сценария normal.

Порядок действий:

1. Проверить ROC-AUC, Precision, Recall, F1-score и Log Loss.
2. Изучить отчет Evidently Model Performance.
3. Проверить качество входных данных.
4. Проверить актуальность модели.
5. При реальной деградации подготовить новую версию модели.
6. Сравнить качество моделей перед заменой.

В эксперименте concept_drift снижение ROC-AUC составило 0.2614.

### MLMonitoringExporterDown

Severity: critical.

Условие: недоступность exporter в течение 1 минуты.

Проверка состояния:

    kubectl get pods -n monitoring -l app=ml-monitoring-exporter

    kubectl logs deployment/ml-monitoring-exporter -n monitoring

    kubectl get endpointslice -n monitoring -l kubernetes.io/service-name=ml-monitoring-exporter

    kubectl get networkpolicy allow-prometheus-ml-exporter -n monitoring

Порядок восстановления:

1. Проверить состояние Deployment и наличие одной реплики.
2. Проверить наличие Docker-образа в Minikube.
3. Проверить ConfigMap ml-monitoring-reports.
4. Проверить Service и NetworkPolicy.
5. При необходимости повторно установить exporter.

    bash k8s/monitoring/ml-exporter/install.sh

После восстановления выполнить:

    python k8s/monitoring/ml-exporter/verify_metrics.py

    python k8s/monitoring/grafana/verify_grafana.py

### MLMonitoringReportsStale

Severity: warning.

Условие: возраст отчетов превышает 86400 секунд
в течение 2 минут.

Порядок действий:

1. Проверить время формирования CSV-отчетов.
2. Проверить наличие исходных данных мониторинга.
3. Повторно выполнить расчет метрик.
4. Обновить ConfigMap и перезапустить exporter.

Подготовка данных:

    .venv-monitoring/bin/python -m src.monitoring.prepare_reference
    .venv-monitoring/bin/python -m src.monitoring.prepare_current

Получение прогнозов:

    .venv/bin/python -m src.monitoring.generate_predictions

Расчет метрик:

    .venv-monitoring/bin/python -m src.monitoring.evidently_drift
    .venv-monitoring/bin/python -m src.monitoring.prediction_drift
    .venv-monitoring/bin/python -m src.monitoring.concept_drift
    .venv-monitoring/bin/python -m src.monitoring.model_performance

Обновление exporter:

    bash k8s/monitoring/ml-exporter/install.sh

Проверка:

    python k8s/monitoring/ml-exporter/verify_metrics.py

Время расчета определяется по самому старому
из четырех агрегированных CSV-отчетов.

### Результаты тестирования ML Alerting

Дата проверки: 29.11.2026.

Зарегистрировано 14 правил Grafana Alerting:
8 инфраструктурных и прикладных, 6 правил ML-мониторинга.

Все 14 правил успешно вычисляются.

Ожидаемые экспериментальные срабатывания:

- MLDataDriftDetected.
- MLConceptDriftDetected.
- MLPerformanceDecay.

Полный жизненный цикл MLMonitoringExporterDown:

| Время (МСК) | Состояние |
|---|---|
| До отключения | Inactive |
| 20:09:09 | Pending |
| 20:10:06 | Firing |
| 20:10:38 | Inactive |

Exporter был временно остановлен путем уменьшения
количества реплик до нуля, затем восстановлен.

После восстановления:

- Exporter: 1/1 Ready.
- Prometheus: 13/13 доступных целей.
- ML-метрики: 51 временной ряд.
- ML PromQL-тесты: 18/18.
- Grafana PromQL-тесты: 6/6.
- Production Smoke Test: успешно.
- Staging Smoke Test: успешно.

### Ограничения ML-мониторинга

- Метрики получены на экспериментальных данных.
- Реальный поток клиентских данных не используется.
- Exporter публикует сохраненные результаты расчетов.
- Автоматическое обновление отчетов по расписанию пока не реализовано.
- Concept Drift проверен на синтетическом сценарии.
- Полный жизненный цикл проверен для MLMonitoringExporterDown.
- Внешние уведомления не настроены.
