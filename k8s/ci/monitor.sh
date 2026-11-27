#!/bin/bash

set -e
set -o pipefail

# Проверяем стабильность приложения
for attempt in 1 2 3
do
    echo "========================================"
    echo "Monitoring check $attempt of 3"
    date -u
    echo "========================================"

    for NAMESPACE in credit-scoring-staging credit-scoring
    do
        echo "Environment: $NAMESPACE"

        # Проверяем состояние ресурсов
        kubectl get deployments,pods,services -n "$NAMESPACE"

        kubectl rollout status deployment/credit-scoring-backend \
            -n "$NAMESPACE" --timeout=60s

        kubectl rollout status deployment/credit-scoring-frontend \
            -n "$NAMESPACE" --timeout=60s

        # Проверяем количество перезапусков
        RESTARTS=$(kubectl get pods -n "$NAMESPACE" \
            -o jsonpath='{.items[*].status.containerStatuses[*].restartCount}')

        echo "Container restarts: $RESTARTS"

        for COUNT in $RESTARTS
        do
            if [ "$COUNT" -gt 0 ]
            then
                echo "Container restart detected"
                exit 1
            fi
        done

        # Проверяем работу приложения
        bash k8s/ci/smoke-test.sh "$NAMESPACE"
    done

    if [ "$attempt" -lt 3 ]
    then
        sleep 10
    fi
done

echo "All monitoring checks passed"
