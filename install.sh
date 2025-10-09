#!/bin/bash
# Installation script for INVOICE_INTELLIGENCE

echo "🚀 Installing INVOICE_INTELLIGENCE..."

# Check Python version
python_version=$(python --version 2>&1 | grep -o '[0-9]\+\.[0-9]\+')
echo "Python version: $python_version"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install Python dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt

# Install system dependencies for pdf2image
echo "Installing system dependencies..."
if command -v apt-get &> /dev/null; then
    # Ubuntu/Debian
    sudo apt-get update
    sudo apt-get install -y poppler-utils
elif command -v yum &> /dev/null; then
    # CentOS/RHEL
    sudo yum install -y poppler-utils
elif command -v brew &> /dev/null; then
    # macOS
    brew install poppler
fi

# Run Django migrations
echo "Running Django migrations..."
python manage.py migrate

# Create logs directory
echo "Creating logs directory..."
mkdir -p logs

# Install frontend dependencies
echo "Installing frontend dependencies..."
cd frontend
npm install
cd ..

# Run tests
echo "Running tests..."
python manage.py test_donut --test-type unit

echo "✅ Installation completed successfully!"
echo ""
echo "To start the development servers:"
echo "Backend: python manage.py runserver"
echo "Frontend: cd frontend && npm start"
echo ""
echo "To run all tests:"
echo "python manage.py test_donut --test-type all --verbose"

