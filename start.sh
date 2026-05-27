#!/bin/bash
echo "========================================"
echo "   Patent Analysis System"
echo "========================================"
echo ""

echo "[1/2] Starting Backend Server..."
cd backend
pip install -r requirements.txt
python main.py &
BACKEND_PID=$!

sleep 5

echo ""
echo "[2/2] Starting Frontend Server..."
cd ../frontend
npm install
npm run dev &
FRONTEND_PID=$!

echo ""
echo "========================================"
echo "   Services Started!"
echo "========================================"
echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:3000"
echo "API Docs: http://localhost:8000/docs"
echo "========================================"
echo ""
echo "Press Ctrl+C to stop all services"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT
wait
