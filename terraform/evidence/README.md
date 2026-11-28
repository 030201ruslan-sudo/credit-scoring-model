# Terraform Evidence

Дата проверки: 28.11.2026.

| File | Description |
|---|---|
| local-validate.log | Проверка локальной конфигурации |
| local-plan.log | План локальной инфраструктуры |
| local-apply.log | Применение локального плана |
| local-state-list.log | Список управляемых ресурсов |
| cloud-validate.log | Проверка облачной конфигурации |
| bootstrap-validate.log | Проверка Bootstrap |
| cloud-providers.log | Список провайдеров и модулей |
| backend-init.log | Инициализация без подключения Backend |
| backend-validate.log | Статическая проверка Backend |

Локальная инфраструктура развернута в Minikube.

Cloud Terraform и шаблон S3 Backend
проверены статически.

Фактическое развертывание в Yandex Cloud
не проводилось.

Файлы Terraform State, учетные данные
и бинарные файлы Plan не публикуются.
