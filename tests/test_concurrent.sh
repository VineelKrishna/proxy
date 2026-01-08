#!/bin/bash
# Concurrent connection tests

PROXY="http://localhost:8888"
NUM_REQUESTS=20

echo "=========================================="
echo "Concurrent Connection Tests"
echo "=========================================="
echo ""

echo "Launching $NUM_REQUESTS concurrent requests..."
echo ""

# Launch multiple curl processes in parallel
for i in $(seq 1 $NUM_REQUESTS); do
    (
        result=$(curl -x $PROXY -s -o /dev/null -w "%{http_code}" http://httpbin.org/delay/1)
        echo "Request $i completed with status: $result"
    ) &
done

# Wait for all background jobs to complete
wait

echo ""
echo "=========================================="
echo "All concurrent requests completed!"
echo "Check logs/access.log to verify all were handled"
echo "=========================================="
