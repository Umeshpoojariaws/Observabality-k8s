# Final Walkthrough: Network Policies & Observability
We have successfully enforced NetworkPolicies on your cluster and fixed your Observability components!

## Fixes Completed
1. **NetworkPolicy Setup:** Migrated your context to the `kind-observability-lab` where standard `NetworkPolicy` elements are perfectly enforced. OrbStack's default CNI (`flannel` with `host-gw`) lacks standard Kubernetes NetworkPolicy support.
2. **Grafana Crash Loop Fix:** Fixed `kube-prometheus-stack-grafana` crashing. Both Prometheus and Loki were set to `isDefault: true`, failing Grafana's startup constraints. Loki is now standard and Prometheus is default.
3. **OTel Collector Deprecation:** Fixed `otel-collector` crash loop by switching the deprecated `logging` exporter in your OpenTelemetry configuration to `debug`.

## Policies Enforcing "Zero Trust"
We applied strict default-denies across pods:
- `frontend` is only allowed to egress to `backend:8000` (Confirmed ALLOWED).
- `frontend` is specifically blocked from hitting your `rabbitmq` and `postgres` dependencies natively. (Confirmed BLOCKED).

## Access Grafana
Grafana is back up. Port-forward the service to view your metrics:
```bash
kubectl port-forward svc/kube-prometheus-stack-grafana -n observability 3000:80
```
Then navigate to http://localhost:3000.
To get your auto-generated admin password, run:
```bash
kubectl get secret -n observability kube-prometheus-stack-grafana -o jsonpath="{.data.admin-password}" | base64 --decode
```
Then navigate to http://localhost:3000.
**Credentials:**
- **Username:** `admin`
- **Password:** `admin`