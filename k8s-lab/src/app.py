import os
import time
import json
import uuid
import pika
import logging
import threading
import requests
import psycopg2
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from prometheus_client import start_http_server, Counter, Histogram

ROLE = os.getenv("ROLE", "frontend")
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")
DB_HOST = os.getenv("DB_HOST", "postgres")
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "ollama")

app = FastAPI()
logging.basicConfig(level=logging.INFO)

REQUEST_COUNT = Counter("http_requests_total", "Total HTTP requests", ["method", "endpoint"])
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "HTTP request latency", ["method", "endpoint"])

@app.middleware("http")
async def monitor_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    REQUEST_LATENCY.labels(request.method, request.url.path).observe(time.time() - start_time)
    REQUEST_COUNT.labels(request.method, request.url.path).inc()
    return response

@app.get("/stress/cpu")
def stress_cpu(seconds: int = 15):
    """Generates high CPU load for a specified number of seconds."""
    import time
    import hashlib
    end_time = time.time() + seconds
    logging.info(f"Generating CPU stress for {seconds}s")
    while time.time() < end_time:
        for _ in range(1000):
            hashlib.sha256(b"stressing_cpu").hexdigest()
    return {"status": "CPU stress complete", "duration": seconds}

@app.get("/stress/mem")
def stress_mem(mb: int = 128):
    """Allocates a large amount of memory."""
    logging.info(f"Generating Memory stress for {mb}MB")
    # Each pointer in a list is ~8 bytes on 64-bit
    data = [0] * (mb * 1024 * 128) 
    time.sleep(15) # Hold it for 15 seconds to let KEDA see it
    del data
    return {"status": "Memory stress complete", "allocated_mb": mb}

if ROLE == "frontend":
    @app.get("/", response_class=HTMLResponse)
    def read_root():
        with open("index.html", "r") as f:
            return f.read()

    @app.post("/submit")
    def submit_task(data: dict):
        prompt = data.get("prompt", "")
        if not prompt:
            return {"error": "Missing prompt"}
        try:
            # Send to backend
            res = requests.post("http://backend:8000/process", json={"prompt": prompt})
            return {"status": "submitted", "backend_response": res.json()}
        except Exception as e:
            logging.error(f"Frontend error: {e}")
            return {"error": str(e)}

elif ROLE == "backend":
    @app.post("/process")
    def process_task(data: dict):
        prompt = data.get("prompt", "hello")
        task_id = str(uuid.uuid4())
        
        # Publish to RabbitMQ
        try:
            connection = pika.BlockingConnection(
                pika.ConnectionParameters(host=RABBITMQ_HOST, credentials=pika.PlainCredentials("test", "test1234"))
            )
            channel = connection.channel()
            channel.queue_declare(queue="llm_tasks", durable=True)
            channel.basic_publish(
                exchange="",
                routing_key="llm_tasks",
                body=json.dumps({"task_id": task_id, "prompt": prompt}),
                properties=pika.BasicProperties(delivery_mode=2)
            )
            connection.close()
            return {"task_id": task_id, "status": "queued"}
        except Exception as e:
            logging.error(f"Backend queue error: {e}")
            return {"error": str(e)}

elif ROLE == "worker":
    def worker_loop():
        logging.info("Starting worker loop...")
        while True:
            try:
                connection = pika.BlockingConnection(
                    pika.ConnectionParameters(host=RABBITMQ_HOST, credentials=pika.PlainCredentials("test", "test1234"))
                )
                channel = connection.channel()
                channel.queue_declare(queue="llm_tasks", durable=True)
                
                # Setup DB connection
                db_conn = psycopg2.connect(
                    host=DB_HOST,
                    user="myuser",
                    password="mypassword",
                    dbname="mydatabase"
                )
                db_cursor = db_conn.cursor()
                # Create table if not exists
                db_cursor.execute("CREATE TABLE IF NOT EXISTS results (id VARCHAR PRIMARY KEY, prompt TEXT, result TEXT)")
                db_conn.commit()

                def callback(ch, method, properties, body):
                    task = json.loads(body)
                    task_id = task["task_id"]
                    prompt = task["prompt"]
                    logging.info(f"Processing task {task_id}")
                    
                    # Query LLM
                    try:
                        # If the prompt says HEAVY, we simulate heavy local work before/instead of LLM
                        if prompt.startswith("HEAVY"):
                            import hashlib
                            logging.info(f"Worker {task_id} performing heavy local CPU task...")
                            end_time = time.time() + 10
                            while time.time() < end_time:
                                for _ in range(1000):
                                    hashlib.sha256(b"stressing_cpu").hexdigest()

                        res = requests.post(f"http://{OLLAMA_HOST}:11434/api/generate", json={
                            "model": "qwen:0.5b",
                            "prompt": prompt,
                            "stream": False
                        })
                        llm_output = res.json().get("response", "Error generating response")
                    except Exception as e:
                        logging.error(f"Ollama error: {e}")
                        llm_output = "LLM unavailable"
                    
                    # Save to DB
                    try:
                        db_cursor.execute(
                            "INSERT INTO results (id, prompt, result) VALUES (%s, %s, %s)",
                            (task_id, prompt, llm_output)
                        )
                        db_conn.commit()
                    except Exception as db_e:
                        logging.error(f"DB error: {db_e}")
                        db_conn.rollback()
                        
                    ch.basic_ack(delivery_tag=method.delivery_tag)

                channel.basic_qos(prefetch_count=1)
                channel.basic_consume(queue="llm_tasks", on_message_callback=callback)
                channel.start_consuming()

            except pika.exceptions.AMQPConnectionError:
                logging.warning("Waiting for RabbitMQ...")
                time.sleep(5)
            except Exception as e:
                logging.error(f"Worker crashed: {e}")
                time.sleep(5)

    threading.Thread(target=worker_loop, daemon=True).start()

    @app.get("/health")
    def health():
        return {"status": "worker running"}

# Start Prometheus metrics server on a separate port
start_http_server(8080)
