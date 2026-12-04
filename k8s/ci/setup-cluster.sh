#!/bin/bash

set -e

# Создаем окружения Staging и Production
for NAMESPACE in credit-scoring-staging credit-scoring
do
    kubectl create namespace "$NAMESPACE"

    kubectl create serviceaccount credit-scoring-api \
        -n "$NAMESPACE"

    kubectl patch serviceaccount credit-scoring-api \
        -n "$NAMESPACE" \
        --type merge \
        -p '{"automountServiceAccountToken":false}'

    # Генерируем временный ключ окружения
    API_KEY=$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')

    kubectl create secret generic credit-scoring-secret \
        --from-literal=API_KEY="$API_KEY" \
        -n "$NAMESPACE"

    unset API_KEY

    # Устанавливаем ограничения ресурсов
    if [ "$NAMESPACE" = "credit-scoring-staging" ]
    then
        kubectl create quota credit-scoring-quota \
            --hard=requests.cpu=1,requests.memory=1Gi,limits.cpu=2,limits.memory=2Gi,pods=10 \
            -n "$NAMESPACE"
    else
        kubectl create quota credit-scoring-quota \
            --hard=requests.cpu=2,requests.memory=2Gi,limits.cpu=4,limits.memory=3Gi,pods=20 \
            -n "$NAMESPACE"
    fi
done

kubectl get namespaces
