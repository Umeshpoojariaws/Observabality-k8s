# 🚀 Kubernetes Observability & Scaling Lab: The Beginner's Guide

Welcome to your local Kubernetes lab! This guide explains how your microservices work, how we track their "health" (metrics), and how they automatically grow (scale) when they get busy.

---

## 🏗️ 1. The Apps: Who does what?
Think of this lab like a **Busy Restaurant**.

### 🎨 The Frontend (The "Storefront")
*   **What it is:** A beautiful web page (Glassmorphism style).
*   **What it does:** It takes orders from you. When you type a prompt and hit "Submit," the Frontend passes that order to the Backend.
*   **Metaphor:** The waiter taking your order.

### 🚥 The Backend (The "Traffic Controller")
*   **What it is:** A Python API (FastAPI).
*   **What it does:** It receives orders from the Frontend and puts them into a "To-Do List" (RabbitMQ). It doesn't do the heavy work; it just makes sure the work is queued up correctly.
*   **Metaphor:** The head chef who writes down orders on the ticket rail.

### 👷 The Worker (The "Heavy Lifter")
*   **What it is:** A Python background process.
*   **What it does:** It watches the To-Do List. When it sees a task, it processes it. If it's a "HEAVY" task, it does intensive math. If it's a normal task, it asks the **AI (Ollama)** for an answer and saves the result in the **Database (PostgreSQL)**.
*   **Metaphor:** The line cooks actually cooking the food.

---

## 📈 2. The Metric Journey: From Code to Chart
How do we know if the "restaurant" is busy? We use **Prometheus** (the data collector) and **Grafana** (the dashboard).

### Step A: The Apps "Shout" their Status (Code)
Inside our Python code (`app.py`), we use a library called `prometheus_client` to count requests:

```python
# 1. Define the counter
REQUEST_COUNT = Counter("http_requests_total", "Total incoming hits")

# 2. Every time a request arrives, we +1 it
@app.middleware("http")
async def count_it(request, call_next):
    REQUEST_COUNT.labels(request.method, request.url.path).inc()
    return await call_next(request)
```

### Step B: The "Scraper" (PodMonitor)
Prometheus doesn't wait for the app to send data. Instead, it "scrapes" (visits) the app every 10 seconds at a special URL: `http://app:8080/metrics`.
We configured this using a **PodMonitor**:
```yaml
spec:
  podMetricsEndpoints:
  - port: metrics   # Visits port 8080
    interval: 10s   # Every 10 seconds
```

### Step C: The Visualization (Grafana)
Grafana asks Prometheus for the data and draws a pretty line.
> **Example Query:** `sum(rate(http_requests_total[1m]))`
> *Translation:* "Show me how many requests arrived per second over the last minute."

---

## ⚖️ 3. The Scaling Brain: How KEDA works
When the restaurant gets too busy, we need more "Waiters" and "Cooks." This is **Autoscaling**.

### The "Autopilot" (KEDA)
Standard Kubernetes is a bit slow at scaling. We use **KEDA** (Kubernetes Event-Driven Autoscaling) because it can look at *external* signals like how many messages are in a queue.

### How it's Configured:
We tell KEDA what to watch using a **ScaledObject**. Here are our three "Triggers":

#### 1. The "Traffic" Trigger (Prometheus)
"If my Frontend receives more than **1.5 requests per second**, add more Frontend pods!"
```yaml
triggers:
- type: prometheus
  metadata:
    query: sum(rate(http_requests_total{app="frontend"}[1m]))
    threshold: "1.5"
```

#### 2. The "Backlog" Trigger (RabbitMQ)
"If there's even **1 message** waiting in the To-Do List, add more Workers immediately!"
```yaml
triggers:
- type: rabbitmq
  metadata:
    queueName: llm_tasks
    queueLength: "1"
```

#### 3. The "Engine Load" Trigger (CPU)
"If the Workers' processors are working harder than **60%**, add more pods to help!"
```yaml
triggers:
- type: prometheus
  metadata:
    query: sum(rate(container_cpu_usage_seconds_total[1m]))
    threshold: "0.06" # 60m CPU
```

---

## 🔒 4. Zero Trust Networking (Network Policies)
Security is critical in microservices. We implement a **"Default Deny"** strategy using native Kubernetes `NetworkPolicy` resources.

### How it works:
1. Every pod starts completely isolated (no traffic allowed in or out).
2. We then explicitly create "allow-lists" (`NetworkPolicies`) that act like firewalls between pods.

### Examples in action:
* **Frontend Isolation**: The frontend is exposed to you, but it is explicitly *blocked* from communicating directly with the `postgresql` database or `rabbitmq`. It can *only* talk to the `backend`.
* **Backend Reach**: The backend acts as the secure mediator. It has explicit rules allowing it to talk to `rabbitmq` and `ollama`.

---

## 🎯 Summary
1.  **You** hit a button on the **Frontend**.
2.  **Prometheus** sees the click and records a "Metric."
3.  **KEDA** sees the "Metric" spike and tells Kubernetes: *"Deploy more pods!"*
4.  **NetworkPolicies** silently inspect all traffic between these actors to enforce Zero Trust security.
5.  **Grafana** draws the spike so you can see it happen in real-time.

**Happy Observability-ing!** 📈
