#!/bin/bash
set -euo pipefail

mkdir -p reports
APP_URL="http://$(minikube ip):30080"
echo "Application URL: $APP_URL"
curl -fsS "$APP_URL/health"
echo

echo "===== HPA before load ====="
kubectl get hpa,deploy,pods -n campusmart | tee reports/hpa-before.txt

echo "===== Normal load ====="
locust -f loadtest/locustfile.py --headless -u 4 -r 2 -t 40s --host "$APP_URL" --csv reports/locust-normal --only-summary

echo "===== Higher load for HPA ====="
locust -f loadtest/locustfile.py --headless -u 18 -r 6 -t 150s --host "$APP_URL" --csv reports/locust-high --only-summary &
LOAD_PID=$!
for i in 1 2 3 4 5 6 7 8 9 10; do
  echo "HPA check $i"
  kubectl get hpa catalog-service-hpa -n campusmart
  kubectl get pods -n campusmart -l app=catalog-service
  sleep 12
done
wait "$LOAD_PID" || true
kubectl get hpa,deploy,pods -n campusmart | tee reports/hpa-after.txt

echo "===== Pod failure and recovery ====="
POD=$(kubectl get pods -n campusmart -l app=catalog-service -o jsonpath='{.items[0].metadata.name}')
echo "Deleting pod $POD"
kubectl delete pod "$POD" -n campusmart
kubectl get pods -n campusmart | tee reports/pod-after-delete.txt
kubectl wait --for=condition=ready pod -l app=catalog-service -n campusmart --timeout=120s
kubectl get pods -n campusmart | tee reports/pod-recovery.txt
curl -fsS "$APP_URL/api/products" | head -c 180
echo
echo "Application stayed reachable after the pod was replaced."

echo "===== Rolling update ====="
: > reports/rolling-health.txt
(
  for i in $(seq 1 40); do
    code=$(curl -s -o /dev/null -w "%{http_code}" "$APP_URL/health" || echo "000")
    echo "$code" >> reports/rolling-health.txt
    sleep 1
  done
) &
ROLL_PID=$!
kubectl rollout restart deployment/frontend -n campusmart
kubectl rollout status deployment/frontend -n campusmart --timeout=180s
wait "$ROLL_PID" || true
kubectl get pods -n campusmart | tee reports/rolling-pods.txt
echo "Health checks during rolling update:"
sort reports/rolling-health.txt | uniq -c

echo "===== Prometheus checks ====="
PROM_URL="http://$(minikube ip):30090"
echo "Prometheus URL: $PROM_URL"
curl -fsS "$PROM_URL/api/v1/query?query=up" | head -c 400
echo
curl -fsS --get "$PROM_URL/api/v1/query" --data-urlencode 'query=sum(rate(catalog_service_requests_total[5m]))' | tee reports/prom-request-rate.txt
echo
curl -fsS --get "$PROM_URL/api/v1/query" --data-urlencode 'query=histogram_quantile(0.95, sum(rate(catalog_service_request_latency_seconds_bucket[5m])) by (le))' | tee reports/prom-latency.txt
echo
curl -fsS --get "$PROM_URL/api/v1/query" --data-urlencode 'query=kube_deployment_status_replicas{namespace="campusmart",deployment="catalog-service"}' | tee reports/prom-replicas.txt
echo

echo "Demo checks finished."
