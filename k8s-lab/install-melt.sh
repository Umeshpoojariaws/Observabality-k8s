#!/bin/bash
set -e

echo "1. Adding Helm repositories..."
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
helm repo update

echo "2. Creating observability namespace..."
kubectl create namespace observability || true

echo "3. Installing Kube-Prometheus-Stack (Metrics & Dashboards)..."
helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack \
  --namespace observability \
  --set grafana.enabled=true \
  --set prometheus.prometheusSpec.serviceMonitorSelectorNilUsesHelmValues=false \
  --set prometheus.prometheusSpec.podMonitorSelectorNilUsesHelmValues=false \
  --set prometheus.prometheusSpec.resources.limits.memory="1024Mi" \
  --set prometheus.prometheusSpec.resources.requests.memory="256Mi" \
  --timeout 15m

echo "4. Installing Loki-Stack (Logs)..."
helm upgrade --install loki grafana/loki-stack \
  --namespace observability \
  --set grafana.enabled=false \
  --set promtail.enabled=true \
  --timeout 15m

echo "5. Installing Tempo (Traces)..."
helm upgrade --install tempo grafana/tempo \
  --namespace observability \
  --timeout 15m

echo "Fixing Grafana Multiple Default Datasources CrashLoop..."
kubectl get configmap loki-loki-stack -n observability -o yaml | sed 's/isDefault: true/isDefault: false/g' | kubectl apply -f - || true
kubectl delete pod -l app.kubernetes.io/name=grafana -n observability || true

echo "MELT stack installed successfully inside the cluster."
