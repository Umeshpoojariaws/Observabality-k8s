# Large-Scale Kubernetes Observability and Scaling Lab

This implementation plan outlines the architecture and deployment strategy for building a comprehensive Kubernetes training lab on your local machine. The lab will feature a complex microservices application (including an LLM), a complete MELT (Metrics, Events, Logs, Traces) observability stack, and advanced autoscaling capabilities.

## User Review Required

> [!WARNING]
> **Resource Constraints (16GB RAM)**
> Running a fully-fledged local Kubernetes cluster (`kind` or `minikube`), a microservices application, a full observability stack (Prometheus, Grafana, Loki, Tempo), and an **LLM** simultaneously will consume a significant amount of RAM. 
> To accommodate your 16GB unified memory constraint, we must be very aggressive with CPU/Memory limits and use a very small LLM model (e.g., `tinyllama` or `qwen:0.5b` via an in-cluster Ollama deployment) to prevent out-of-memory (OOM) crashes and system swapping.

> [!IMPORTANT]
> **Prerequisites**
> Before we execute this plan, make sure you have the following installed on your Mac:
> - Docker Desktop (or OrbStack/Colima, which are much more lightweight and recommended for this setup)
> - `kind` or `k3d` (for local Kubernetes)
> - `kubectl`
> - `helm` (for deploying stack components)
> - `k9s` (optional, but highly recommended for CLI observability)

## Output Architecture

```mermaid
graph TD;
    subgraph Local Kubernetes Cluster
        subgraph Microservices App
            FE[Frontend UI]
            BE[Backend API]
            DB[(PostgreSQL)]
            Q[RabbitMQ/Redis]
            Cons[Worker/Consumers]
            LLM[Ollama - Tiny Model]
            
            FE <--> BE
            BE <--> DB
            BE <--> Q
            BE <--> LLM
            Q <--> Cons
        end

        subgraph Observability Stack
            Prom[Prometheus]
            Graf[Grafana]
            Loki[Loki & Promtail]
            Tempo[Tempo / Jaeger]
            OTel[OpenTelemetry Collector]
            
            FE & BE & Cons -.-> OTel
            OTel -.->|Metrics| Prom
            OTel -.->|Traces| Tempo
            Loki -.-> Graf
            Prom -.-> Graf
            Tempo -.-> Graf
        end

        subgraph Autoscaling
            KEDA[KEDA]
            HPA[Horizontal Pod Autoscaler]
            KEDA -.-> Prom
            KEDA -.-> Q
            KEDA -->|Scales| Cons
            KEDA -->|Scales| BE
        end
    end
```

## Proposed Execution Stages

We will break the setup into manageable stages so you can learn and test each component incrementally.

### Stage 1: Cluster Setup & Application Deployment
1. **Provision local cluster**: We will use `kind` (Kubernetes IN Docker) with a custom configuration to expose NodePorts.
2. **Deploy Microservices**: Instead of an overly complex demo, we will deploy a custom lightweight Python/Go microservices stack:
   - **Frontend**: A simple web UI to submit tasks.
   - **Backend**: An API that receives tasks, logs them, and pushes them to a message queue (RabbitMQ/Redis).
   - **Database**: PostgreSQL for persistent state.
   - **LLM**: An Ollama pod loaded with `tinyllama` to generate responses (e.g., summarizing text).
   - **Consumers**: Worker pods that pull tasks from the queue, query the LLM, and update the DB.

### Stage 2: MELT Observability Stack
1. **Metrics**: Deploy the `kube-prometheus-stack` Helm chart (Prometheus, Grafana, Node Exporter, Kube State Metrics).
2. **Logs**: Deploy `loki-stack` (Promtail + Loki). Promtail will collect all container logs.
3. **Traces**: Deploy Grafana `Tempo` and configure the microservices to emit traces using `OpenTelemetry`.
4. **Events**: Configure Kubernetes Events to be shipped to Loki (using `kubernetes-event-exporter`).
5. **Dashboarding**: We will configure Grafana dashboards to visualize everything in a unified view.

### Stage 3: KEDA Autoscaling
1. **Deploy KEDA**: Install KEDA using Helm.
2. **Queue-based Scaling**: Configure a `ScaledObject` to monitor the message queue (RabbitMQ/Redis). When the queue length grows, KEDA will scale up the "Consumer" worker pods.
3. **Metrics-based (Prometheus) Scaling**: Configure another `ScaledObject` to monitor the HTTP request rate metrics from Prometheus, automatically scaling the "Frontend/Backend" pods when traffic spikes.

### Stage 4: Load Testing & Verification
1. We will use `k6` or `hey` to generate load against the Frontend.
2. You will observe in real-time (via Grafana) how metrics spike, traces are generated, logs flow, and KEDA triggers scaling events.

## Open Questions

1. **Local Kubernetes Engine Tool**: Do you prefer `kind`, `minikube`, or `k3d`? (I recommend `kind` or `k3d`)
2. **Container Engine**: Are you using Docker explicitly? (If you suffer from RAM issues, consider OrbStack on your Mac as it is much more efficient).
3. **Application Stack**: Are you okay with me writing the custom microservices (Python FastAPI + standard libraries), or do you want to use a pre-existing demo app (like Google's Online Boutique, which doesn't have an LLM component)?
4. **Do you currently have `helm`, `docker`, and `kind/k3d` installed?** We can automate their installation if needed.

## Verification Plan

### Automated Tests
- Scripts to verify all pods in all namespaces are in a `Running` state.
- Bash scripts to port-forward services and inject load.

### Manual Verification
- You will open Grafana in your local browser.
- You will run a load test command.
- You will watch the dashboards react and the pods dynamically scale up via `watch kubectl get pods`.

# Plan: Zero Trust Networking & Observability Fixes

The goal is to enhance the lab's security and observability by enforcing native Kubernetes NetworkPolicies and fixing several crash loops in the MELT stack.

## Expected Architecture Changes

### Cluster Migration
- Move from OrbStack's default cluster (which uses `flannel` in a mode that doesn't enforce standard NetworkPolicies) to a `kind` cluster named `kind-observability-lab`.

### Network Security (Zero Trust)
- Implement `NetworkPolicy` resources that explicitly deny all traffic by default and selectively open necessary ports:
  - Frontend only allowed to talk to Backend.
  - Backend allowed to talk to RabbitMQ, PostgreSQL, and Ollama.
  - Workers allowed to talk to RabbitMQ, PostgreSQL, and Ollama.

### Observability Fixes
- Fix Grafana startup crash loop by ensuring only a single Default Data Source exists (Prometheus).
- Fix OTel Collector crash loop by replacing the deprecated `logging` exporter with `debug`.

## Verification Plan
- **Frontend Isolation**: Run a python shell inside the `frontend` pod to confirm it can reach `backend:8000` but timeouts connecting to `rabbitmq:5672` and `postgres:5432`.
- **Dashboard Stability**: Verify both `otel-collector` and `kube-prometheus-stack-grafana` run reliably without `CrashLoopBackOff`.

