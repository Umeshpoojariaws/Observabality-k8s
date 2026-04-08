#!/bin/bash

# Target Frontend URL (Assumes port-forward on 8000)
FRONTEND_URL="http://localhost:8000"

echo "💣 Triggering 10 HEAVY Worker Tasks (CPU intensive)..."
for i in {1..10}
do
  curl -s -X POST "$FRONTEND_URL/submit" \
    -H "Content-Type: application/json" \
    -d "{\"prompt\": \"HEAVY task $i\"}" > /dev/null
done
echo "Worker tasks sent. Each takes ~10s of high CPU."

echo "💾 Starting Memory Stress on Frontend (150MB burst)..."
curl -s "$FRONTEND_URL/stress/mem?mb=150" &

echo ""
echo "👀 WATCH NOW:"
echo "   watch -n 1 'kubectl get hpa keda-hpa-worker-scaledobject'"
echo "   watch -n 1 'kubectl get pods -l app=worker'"
echo ""
