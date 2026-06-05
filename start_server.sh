#!/bin/bash
cd /home/zjr/scripts/stock-analysis
/home/zjr/.hermes/hermes-agent/venv/bin/python stock_server.py 8080 > /tmp/stock_server.log 2>&1 &
disown
echo $! > /tmp/stock_server.pid
