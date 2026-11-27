#!/bin/bash

set -e
set -o pipefail

ENVIRONMENT=$1

# Выбираем окружение
if [ "$ENVIRONMENT" = "staging" ]
then
    NAMESPACE=credit-scoring-staging
elif [ "$ENVIRONMENT" = "production" ]
then
    NAMESPACE=credit-scoring
else
    echo "Unknown environment"
    exit 1
fi

# Развертываем образы из CI/CD
kubectl kustomize "k8s/overlays/$ENVIRONMENT" \
    | sed 's|image: credit-scoring-backend:v5|image: credit-scoring-backend:ci|' \
    | sed 's|image: credit-scoring-frontend:v4|image: credit-scoring-frontend:ci|' \
    | kubectl apply -f -

# Проверяем развертывание
kubectl rollout status deployment/credit-scoring-backend \
    -n "$NAMESPACE" --timeout=180s

kubectl rollout status deployment/credit-scoring-frontend \
    -n "$NAMESPACE" --timeout=180s

# Проверяем состояние приложения
kubectl get deployments,pods,services -n "$NAMESPACE"

echo "Deployment to $ENVIRONMENT completed"
