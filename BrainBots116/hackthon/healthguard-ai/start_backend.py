#!/usr/bin/env python3
"""
HealthGuard AI — Quick Start Script
Run this from the healthguard-ai directory to start the backend.
"""
import subprocess
import sys
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/backend")
sys.path.insert(0, "backend")

print("🏥 Starting HealthGuard AI Backend...")
print("📊 API docs: http://localhost:8000/docs")
print("🔗 API base: http://localhost:8000/api")
print("Press Ctrl+C to stop\n")

subprocess.run([
    sys.executable, "-m", "uvicorn", "main:app",
    "--reload", "--port", "8000", "--host", "0.0.0.0"
])
