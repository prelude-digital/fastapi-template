#!/bin/bash

# Flask Bulletin Generator Setup and Run Script

set -e

echo "Flask Bulletin Generator"
echo "======================="

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

# Check if pip is available
if ! command -v pip &> /dev/null && ! command -v pip3 &> /dev/null; then
    echo "❌ pip is required but not installed."
    exit 1
fi

# Function to install dependencies
install_deps() {
    echo "📦 Installing Python dependencies..."
    
    # Use pip3 if available, otherwise pip
    PIP_CMD="pip"
    if command -v pip3 &> /dev/null; then
        PIP_CMD="pip3"
    fi
    
    $PIP_CMD install -r requirements.txt
    echo "✅ Dependencies installed successfully"
}

# Function to run the application
run_app() {
    echo "🚀 Starting Flask Bulletin Generator..."
    echo "   Service will be available at: http://localhost:5000"
    echo "   Press Ctrl+C to stop the service"
    echo ""
    python3 app.py
}

# Function to run tests
run_tests() {
    echo "🧪 Running test suite..."
    echo "   Make sure the Flask app is running on http://localhost:5000"
    echo ""
    python3 test_example.py
}

# Function to show usage
show_usage() {
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  install    Install Python dependencies"
    echo "  run        Start the Flask application"
    echo "  test       Run the test suite (requires app to be running)"
    echo "  help       Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 install && $0 run"
    echo "  $0 test  # (in another terminal)"
}

# Parse command line arguments
case "${1:-run}" in
    "install")
        install_deps
        ;;
    "run")
        run_app
        ;;
    "test")
        run_tests
        ;;
    "help"|"--help"|"-h")
        show_usage
        ;;
    *)
        echo "❌ Unknown command: $1"
        echo ""
        show_usage
        exit 1
        ;;
esac