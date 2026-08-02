#!/bin/bash

cd /Users/sanyapuri/ai-recipe-generator || exit

source venv/bin/activate

# Stop old servers
pkill -f "uvicorn app.main:app" 2>/dev/null
pkill -f "http.server 5500" 2>/dev/null

sleep 1

# Start backend
python3 -m uvicorn app.main:app --reload &

# Start frontend
cd frontend || exit
python3 -m http.server 5500 &

sleep 2

# Open only frontend
open http://127.0.0.1:5500

wait
