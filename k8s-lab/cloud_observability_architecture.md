# Kubernetes Cloud Observability Architecture

This document describes the high-level flow of **Logs**, **Metrics**, and **Events** from a local Kubernetes cluster (like your `k8s-lab`) to a production-grade Cloud environment using Object Storage (S3/GCS).

---

## 🏗️ The Cloud-Native Architecture

This diagram shows how data flows from your application pods into long-term cloud storage.

```mermaid
graph TD;
    subgraph "Kubernetes Node"
        App[Application Pod]
        Disk[/var/log/pods/*.log]
        Promtail[Promtail Agent]
        Prom[Prometheus Server]
    end

    subgraph "Observability Backend"
        Loki[Loki - Log Database]
        Thanos[Thanos - Long-term Metrics]
    end

    subgraph "Cloud Object Storage (Bucket)"
        LogIndex[(Log Index)]
        LogChunks[(Log Chunks)]
        MetricsArchive[(Metrics Archive)]
    end

    subgraph "Visualization & Scaling"
        Grafana[Grafana Dashboard]
        KEDA[KEDA Operator]
    end

    %% Logs Flow
    App -->|Write stdout/stderr| Disk
    Promtail -->|Read/Tail| Disk
    Promtail -->|HTTP Push| Loki
    Loki -->|Flush Chunks| LogChunks
    Loki -->|Sync Index| LogIndex

    %% Metrics Flow
    Prom -->|Scrape /metrics| App
    Prom -->|Archive Blocks| Thanos
    Thanos -->|Ship Blocks| MetricsArchive

    %% Insights & Scaling
    Grafana -->|LogQL Request| Loki
    Grafana -->|PromQL Request| Prom
    Loki -.->|Read Chunks| Grafana
    KEDA -->|Query Metrics| Prom
    KEDA -->|Scale Decision| App

    style Cloud Object Storage (Bucket) fill:#f9f,stroke:#333,stroke-width:2px
    style Observability Backend fill:#bbf,stroke:#333,stroke-width:2px
```

---

## 1. The Log Lifecycle: "Capture to Bucket"

In a cloud environment, we minimize expensive SSD usage by offloading raw log data to object storage.

| Stage | Process | Cloud Implementation |
| :--- | :--- | :--- |
| **Generation** | App writes to `stdout`. | Standard Kubernetes container runtime captures this. |
| **Shipping** | **Promtail** (DaemonSet) scans local files. | Promtail adds labels (pod, namespace) but is **stateless**. |
| **Buffering** | **Loki Ingester** holds logs in memory. | Logs are batched to create "chunks" for efficient storage. |
| **Persistent Storage** | **Loki** flushes to **S3/GCS**. | Logs are stored as **Chunks** (actual content) and **Index** (metadata pointers). |
| **Retrieval** | **Grafana** queries Loki. | Loki only downloads the specific chunks needed for your search, saving egress costs. |

---

## 2. The Metric Lifecycle: "Scrape to Archive"

Metrics are numerical time-series data used for dashboards and scaling.

-   **Scraping**: Prometheus visits your app's `8080/metrics` every 10-30 seconds.
-   **Local Storage**: Prometheus keeps the last 2-6 hours of data on a fast disk for immediate queries.
-   **Cloud Archiving**: Tools like **Thanos** or **Cortex** watch these 2-hour blocks and upload them to a **Cloud Bucket**.
-   **Infinite Retention**: By using a bucket, you can keep metrics for years for pennies, allowing for "Year-over-Year" performance comparisons.

---

## 3. The "Brain": KEDA Scaling Loop

KEDA (Kubernetes Event-Driven Autoscaling) ensures your app reacts to load *before* it crashes.

1.  **Metric Querying**: KEDA identifies a "Trigger" (e.g., Prometheus query `rate(http_requests_total[1m])`).
2.  **Polling**: Every `pollingInterval` (e.g., 5s), the KEDA operator calculates the current load by asking Prometheus.
3.  **HPA Coordination**: KEDA doesn't scale pods directly; it creates a **Horizontal Pod Autoscaler (HPA)** and feeds it the metrics it found.
4.  **Reaction**: If the threshold is exceeded (e.g., > 1.5 req/s), Kubernetes creates new pods. Since the new pods are automatically labeled, **Promtail** and **Prometheus** immediately start monitoring them.

---

## 📦 Summary of Storage Costs

| Data Type | Storage Location | Relative Cost | Retention |
| :--- | :--- | :--- | :--- |
| **Active Logs** | Node SSD (Disk) | High | 1-2 Days |
| **Archived Logs** | Cloud Bucket (S3/GCS) | **Ultra Low** | 90+ Days |
| **Active Metrics** | Prometheus SSD | High | 6-15 Hours |
| **Archived Metrics** | Cloud Bucket | **Ultra Low** | 1+ Year |

---

**File Location:** `file:///Volumes/user-data/Workspace/project/observabality-app/k8s-lab/cloud_observability_architecture.md`
