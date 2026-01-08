#!/bin/bash
# Domain filtering tests

PROXY="http://localhost:8888"

echo "=========================================="
echo "Domain Filtering Tests"
echo "=========================================="
echo ""

echo "Test 1: Request to allowed domain (should succeed)"
echo "---------------------------------------------------"
curl -x $PROXY -s -o /dev/null -w "Status: %{http_code}\n" http://example.com
echo ""

echo "Test 2: Request to blocked domain (should return 403)"
echo "------------------------------------------------------"
curl -x $PROXY -s -o /dev/null -w "Status: %{http_code}\n" http://example-blocked.com
echo ""

echo "Test 3: Request to wildcard blocked domain (should return 403)"
echo "---------------------------------------------------------------"
curl -x $PROXY -s -o /dev/null -w "Status: %{http_code}\n" http://test.ads.example.com
echo ""

echo "Test 4: Request to another blocked domain (should return 403)"
echo "--------------------------------------------------------------"
curl -x $PROXY -s -o /dev/null -w "Status: %{http_code}\n" http://malicious-site.org
echo ""

echo "Test 5: Request to allowed domain after blocked (should succeed)"
echo "-----------------------------------------------------------------"
curl -x $PROXY -s -o /dev/null -w "Status: %{http_code}\n" http://httpbin.org/get
echo ""

echo "=========================================="
echo "Filtering tests completed!"
echo "Check logs/access.log for BLOCKED entries"
echo "=========================================="
