#!/bin/bash

# Auto Engineering AI - Local Development Startup Script

echo "=========================================="
echo "  Auto Engineering AI - Local Dev Setup"
echo "=========================================="

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Python 3 is required but not installed. Please install Python 3.9+"
    exit 1
fi

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "Node.js is required but not installed. Please install Node.js 18+"
    exit 1
fi

echo ""
echo -e "${BLUE}Step 1: Setting up Python backend...${NC}"

cd "$SCRIPT_DIR/api"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install Python dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt --quiet

echo ""
echo -e "${BLUE}Step 2: Setting up Next.js frontend...${NC}"

cd "$SCRIPT_DIR/frontend"

# Install Node.js dependencies if needed
if [ ! -d "node_modules" ]; then
    echo "Installing Node.js dependencies..."
    npm install
fi

echo ""
echo -e "${BLUE}Step 3: Starting services...${NC}"

# Start the Python API in background
cd "$SCRIPT_DIR/api"
echo "Starting Python API on port 5002..."
source venv/bin/activate
python3 app.py &
API_PID=$!

# Wait a moment for API to start
sleep 3

# Start the Next.js frontend
cd "$SCRIPT_DIR/frontend"
echo "Starting Next.js frontend on port 3000..."
npm run dev &
FRONTEND_PID=$!

echo ""
echo -e "${GREEN}=========================================="
echo "  Services Started!"
echo "==========================================${NC}"
echo ""
echo "Frontend: http://localhost:3000"
echo "API:      http://localhost:5002"
echo ""
echo "Press Ctrl+C to stop all services"

# Handle cleanup on exit
cleanup() {
    echo ""
    echo "Stopping services..."
    kill $API_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    exit 0
}

trap cleanup SIGINT SIGTERM

# Wait for both processes
wait
