#!/bin/bash

echo "================================================"
echo "RAG Document Chat - Setup Script for Unix/Mac"
echo "================================================"
echo ""

# Check Python installation
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python is not installed or not in PATH"
    echo "Please install Python 3.9 or higher"
    exit 1
fi

# Check Node.js installation
if ! command -v node &> /dev/null; then
    echo "ERROR: Node.js is not installed or not in PATH"
    echo "Please install Node.js 16 or higher"
    exit 1
fi

echo "Python and Node.js found!"
echo ""

# Setup Backend
echo "================================================"
echo "Setting up Backend..."
echo "================================================"
cd backend

echo "Creating virtual environment..."
python3 -m venv venv

echo "Activating virtual environment..."
source venv/bin/activate

echo "Installing Python dependencies..."
pip install -r requirements.txt

echo ""
echo "Backend setup complete!"
echo ""

# Check .env file
if [ ! -f .env ]; then
    echo "WARNING: .env file not found!"
    echo "Please copy .env.example to .env and add your API keys"
    echo ""
fi

cd ..

# Setup Frontend
echo "================================================"
echo "Setting up Frontend..."
echo "================================================"
cd frontend

echo "Installing Node.js dependencies..."
npm install

echo ""
echo "Frontend setup complete!"
echo ""

cd ..

# Summary
echo "================================================"
echo "Setup Complete!"
echo "================================================"
echo ""
echo "IMPORTANT: Configure your API keys in backend/.env"
echo ""
echo "To start the application:"
echo ""
echo "1. Start Backend:"
echo "   cd backend"
echo "   source venv/bin/activate"
echo "   python main.py"
echo ""
echo "2. Start Frontend (in new terminal):"
echo "   cd frontend"
echo "   npm run dev"
echo ""
echo "See README.md for detailed instructions"
echo "================================================"
