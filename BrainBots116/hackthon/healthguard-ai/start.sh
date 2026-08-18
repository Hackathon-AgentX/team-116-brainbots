#!/bin/bash
# HealthGuard AI — Startup Script (macOS/Linux)

echo ""
echo "========================================="
echo "  HealthGuard AI — Starting Up"
echo "========================================="
echo ""

# Start backend
echo "Starting Backend (FastAPI) on port 8000..."
cd "$(dirname "$0")/backend"
python -m uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!

# Wait for backend
sleep 3

# Start frontend
echo "Starting Frontend (React + Vite) on port 5173..."
cd "$(dirname "$0")/frontend"
npm run dev &
FRONTEND_PID=$!

echo ""
echo "========================================="
echo "  Backend:  http://localhost:8000"
echo "  Frontend: http://localhost:5173"
echo "  API Docs: http://localhost:8000/docs"
echo "========================================="
echo ""
echo "Press Ctrl+C to stop all services"

# Wait and cleanup
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
