#!/bin/bash
# Basic HTTP forwarding tests for the proxy server

PROXY="http://localhost:8888"

echo "=========================================="
echo "Basic HTTP Forwarding Tests"
echo "=========================================="
echo ""

echo "Test 1: Simple GET request"
echo "----------------------------"
curl -x $PROXY -s -o /dev/null -w "Status: %{http_code}\n" http://example.com
echo ""

echo "Test 2: GET request with response body"
echo "---------------------------------------"
curl -x $PROXY -s http://example.com | head -n 5
echo "..."
echo ""

echo "Test 3: HEAD request"
echo "--------------------"
curl -x $PROXY -I -s http://example.com | head -n 5
echo ""

echo "Test 4: GET request to different domain"
echo "----------------------------------------"
curl -x $PROXY -s -o /dev/null -w "Status: %{http_code}\n" http://httpbin.org/get
echo ""

echo "Test 5: Request with query parameters"
echo "--------------------------------------"
curl -x $PROXY -s -o /dev/null -w "Status: %{http_code}\n" "http://httpbin.org/get?param1=value1&param2=value2"
echo ""

echo "Test 6: POST request with data"
echo "-------------------------------"
curl -x $PROXY -X POST -d "test=data" -s -o /dev/null -w "Status: %{http_code}\n" http://httpbin.org/post
echo ""

echo "=========================================="
echo "Basic tests completed!"
echo "Check logs/access.log for details"
echo "=========================================="
