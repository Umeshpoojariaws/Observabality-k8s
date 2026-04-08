echo "Checking for existing Port Forward to Frontend..."
if ! lsof -i:8000 > /dev/null; then
  echo "Starting Port Forwarding to Frontend (listening on localhost:8000)..."
  kubectl port-forward svc/frontend 8000:8000 &
  PORT_PID=$!
  sleep 2
else
  echo "Port 8000 already in use, assuming existing port-forward is active."
fi

echo "Injecting load..."
for i in {1..200}; do
  curl -s -X POST "http://localhost:8000/submit" \
    -H "Content-Type: application/json" \
    -d "{\"prompt\": \"generate a summary of $i\"}" > /dev/null
  if (( i % 20 == 0 )); then
    echo "Sent $i HTTP requests..."
  fi
  sleep 0.1
done

if [ ! -z "$PORT_PID" ]; then
  echo "Killing port-forward..."
  kill $PORT_PID
fi
echo "Load test complete!"
