#!/bin/bash
# HTTPS tunneling tests using CONNECT method

PROXY="localhost:8888"

echo "=========================================="
echo "HTTPS Tunneling Tests (CONNECT Method)"
echo "=========================================="
echo ""

echo "Test 1: HTTPS request to Google"
echo "--------------------------------"
curl -x $PROXY -s -o /dev/null -w "Status: %{http_code}\n" https://www.google.com
echo ""

echo "Test 2: HTTPS request to GitHub"
echo "--------------------------------"
curl -x $PROXY -s -o /dev/null -w "Status: %{http_code}\n" https://www.github.com
echo ""

echo "Test 3: HTTPS request with response body"
echo "-----------------------------------------"
curl -x $PROXY -s https://httpbin.org/get | head -n 10
echo "..."
echo ""

echo "Test 4: HTTPS POST request"
echo "--------------------------"
curl -x $PROXY -X POST -d "test=data" -s -o /dev/null -w "Status: %{http_code}\n" https://httpbin.org/post
echo ""

echo "=========================================="
echo "HTTPS tests completed!"
echo "Check logs/access.log for CONNECT entries"
echo "=========================================="
