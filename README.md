# 🚀 Observability & Autoscaling K8s Lab

A comprehensive, local Kubernetes lab designed to demonstrate modern cloud-native observability (MELT stack), event-driven autoscaling with **KEDA**, and **Zero Trust** security using native Kubernetes NetworkPolicies.

---

## 🏗️ System Architecture

This lab simulates a professional microservices environment, including a frontend UI, a FastAPI backend, background workers, and AI-powered task processing.

```mermaid
graph TD;
    subgraph "Local Kubernetes Cluster (kind)"
        subgraph "Microservices App"
            FE["Frontend UI (Glassmorphism)"]
            BE["Backend API (FastAPI)"]
            DB["PostgreSQL"]
            Q["RabbitMQ"]
            Cons["Worker/Consumers"]
            LLM["Ollama (Tiny Model)"]
            
            FE <--> BE
            BE <--> DB
            BE <--> Q
            BE <--> LLM
            Q <--> Cons
        end

        subgraph "Observability Stack (MELT)"
            Prom["Prometheus (Metrics)"]
            Graf["Grafana (Dashboards)"]
            Loki["Loki (Logs)"]
            Tempo["Tempo (Traces)"]
            OTel["OpenTelemetry Collector"]
            
            FE & BE & Cons -.-> OTel
            OTel -.->|Metrics| Prom
            OTel -.->|Traces| Tempo
            Loki -.-> Graf
            Prom -.-> Graf
            Tempo -.-> Graf
        end

        subgraph "Autoscaling (KEDA)"
            KEDA_CNTRL["KEDA Controller"]
            KEDA_CNTRL -.-> Prom
            KEDA_CNTRL -.-> Q
            KEDA_CNTRL -->|Scale| Cons
            KEDA_CNTRL -->|Scale| BE
        end
    end
```

---

## 📈 The MELT Stack

We implement a complete **Metrics, Events, Logs, and Traces** observability pipeline:

- **Metrics**: Exposed via `prometheus_client` in Python apps and scraped by **Prometheus**.
- **Events**: Kubernetes system events are exported to the logging layer for audit.
- **Logs**: Aggregated using **Promtail** and stored in **Loki**.
- **Traces**: Distributed tracing implemented with **OpenTelemetry** and visualized in **Tempo**.

---

## ⚖️ Event-Driven Scaling (KEDA)

The lab moves beyond traditional CPU/Memory scaling by utilizing **KEDA** to trigger scaling based on:
1.  **Traffic Spikes**: Scaling the Frontend when request rates exceed 1.5 req/sec (Prometheus trigger).
2.  **Backlog Pressure**: Scaling Workers immediately when messages appear in the RabbitMQ queue.
3.  **Engine Load**: Scaling as a fallback when CPU usage crosses 60%.

---

## 🔒 Zero Trust Security

Security is enforced at the network level using **Kubernetes NetworkPolicies**:
- **Default Deny**: All traffic is blocked by default.
- **Explicit Allow**: Fine-grained rules define exactly which services can communicate (e.g., Frontend can talk to Backend, but *not* to the Database).

---

## 🛠️ Getting Started

### Prerequisites
- **Docker Desktop** (or OrbStack/Colima)
- **kind** (Kubernetes IN Docker)
- **kubectl** & **helm**
- At least 16GB RAM recommended.

### 1. Setup the Cluster
```bash
cd k8s-lab
kind create cluster --config kind-config.yaml --name observability-lab
```

### 2. Install the MELT Stack
```bash
./install-melt.sh
```

### 3. Deploy the Applications
```bash
kubectl apply -f apps/
```

---

## 🧪 Verification & Stress Testing

To see the observability stack and autoscaling in action, run a stress test:

```bash
# Generate load on the frontend
./stress-test.sh
```

**What to watch for:**
- Open **Grafana** (`http://localhost:3000`) to see the metrics spike.
- Watch pods scale in real-time: `watch kubectl get pods`.
- Verify traces in **Tempo** to see the lifecycle of a request from Frontend to Worker.

---

## 📁 Project Structure

```text
.
├── k8s-lab/
│   ├── apps/               # K8s manifests for the microservices
│   ├── src/                # Source code (Python/FastAPI)
│   ├── install-melt.sh     # MELT stack installation script
│   ├── kind-config.yaml    # Local cluster configuration
│   ├── stress-test.sh      # Load generation script
│   └── docs/               # Detailed guides and architecture docs
└── README.md               # You are here!
```

---
*Created for the Observability Lab project.*
