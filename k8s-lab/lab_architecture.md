# 🏗️ Lab Architecture: MELT & Scaling

This document contains visual diagrams to help you understand how your lab is "wired" together.

---

## 🚦 1. The MELT Data Flow (Telemetry)
This diagram shows how different types of data are pulled from your applications and stored in the "Vaults" (Prometheus, Loki, Tempo).

```mermaid
graph TD
    subgraph "Your Application Pods"
        App[Python Microservice]
        Logs[Stdout/Stderr Logs]
        Metrics[Prometheus Endpoints]
        Traces[OTEL Spans]
    end

    subgraph "The Collectors (The Shippers)"
        Promtail[Promtail DaemonSet]
        Scraper[Prometheus Scraper]
        Collector[OTEL Collector]
    end

    subgraph "The Storage (The Vaults)"
        Loki[(Loki: Log Storage)]
        Prom[(Prometheus: Metric Storage)]
        Tempo[(Tempo: Trace Storage)]
    end

    subgraph "The Visualization (The Screen)"
        Grafana{Grafana Dashboard}
    end

    %% Data Flow
    Logs -->|Scans files| Promtail
    Promtail -->|Pushes| Loki
    
    Metrics --- Scraper
    Scraper -->|Pulls| Prom
    
    Traces -->|Sends OTLP| Collector
    Collector -->|Forwards| Tempo

    %% Visualization Flow
    Loki --> Grafana
    Prom --> Grafana
    Tempo --> Grafana
```

---

## ⚖️ 2. The Scaling Feedback Loop
This diagram shows the "Loop" that KEDA uses to decide when to add more pods.

```mermaid
graph LR
    subgraph "Traffic & Work"
        User((User Load))
        Queue[RabbitMQ Queue]
    end

    subgraph "Observation"
        PromData[(Prometheus Metrics)]
        RabbitData[Queue Length]
    end

    subgraph "Decision Center (KEDA)"
        KEDA{KEDA Operator}
        Rule1[Rule: If Rate > 1.5]
        Rule2[Rule: If Queue > 1]
    end

    subgraph "Action"
        HPA[Kubernetes HPA]
        Scale[Deployment Replicas]
    end

    %% Scaling Loop Flow
    User --> PromData
    Queue --> RabbitData
    
    PromData --> KEDA
    RabbitData --> KEDA
    
    KEDA -->|Calculates| Rule1
    KEDA -->|Calculates| Rule2
    
    Rule1 --> HPA
    Rule2 --> HPA
    
    HPA -->|Modify| Scale
    Scale -->|Creates| NewPods[New Service Pods]
```

### 🧠 How to read these:
*   **The MELT Diagram**: Follow the arrow from **App ➡️ Collector ➡️ Storage ➡️ Grafana**. This is a one-way street where data is just being reported.
*   **The Scaling Diagram**: This is a **Circle**. Increased Traffic ➡️ Higher Metrics ➡️ KEDA scales up ➡️ More Pods handle traffic ➡️ Metrics stabilize.
*   **The Network Diagram** (Below): Shows the strict "Zero Trust" allow-lists that prevent unauthorized lateral movement.

---

## 🔒 3. Zero Trust Networking (The Firewalls)
By default, all pods are heavily isolated. This diagram shows the *only* authorized communication paths dictated by Kubernetes `NetworkPolicy`.

```mermaid
graph TD
    User([User / Browser])
    
    subgraph "DMZ (Public Facing)"
        FE[Frontend Service]
    end

    subgraph "Internal Services (Protected)"
        BE[Backend API]
        Worker[Celery Worker]
    end

    subgraph "Data & Queues (Strict Isolation)"
        RMQ[(RabbitMQ)]
        DB[(PostgreSQL)]
        LLM[Ollama Model Engine]
    end

    %% Authorized Traffic
    User -->|Ingress: 8000| FE
    FE -->|Egress: 8000| BE
    
    BE -->|Egress: 5672| RMQ
    BE -->|Egress: 11434| LLM
    
    Worker -->|Egress: 5672| RMQ
    Worker -->|Egress: 5432| DB
    Worker -->|Egress: 11434| LLM

    %% Blocked Examples (Red lines for visual aid, not actually connected in Mermaid syntax natively without styling but conceptual)
    classDef blocked stroke:#f00,stroke-width:2px,stroke-dasharray: 5 5;
    FE -.->|❌ BLOCKED| RMQ
    FE -.->|❌ BLOCKED| DB
```

**Would you like me to add more detail to any specific part of these diagrams?**
