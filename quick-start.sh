#!/bin/bash
# Quick deployment starter script

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Resume RAG API - Quick Start Deployment          ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════╝${NC}\n"

# Function to print colored output
print_step() {
    echo -e "${BLUE}▶${NC} $1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

# Check for required commands
check_command() {
    if ! command -v $1 &> /dev/null; then
        print_error "$1 is not installed"
        return 1
    fi
    return 0
}

# Step 1: Environment Setup
print_step "Step 1: Environment Setup"

if [ ! -f .env ]; then
    if [ -f .env.example ]; then
        cp .env.example .env
        print_success ".env created from .env.example"
        print_warning "Please review and edit .env with your settings"
    else
        print_error ".env.example not found"
        exit 1
    fi
else
    print_success ".env already exists"
fi

# Step 2: Create directories
print_step "Step 2: Creating Data Directories"

mkdir -p data/pdf data/vector_store
print_success "Data directories ready"

# Step 3: Python environment
print_step "Step 3: Python Environment"

if check_command python3; then
    print_success "Python 3 found"
    PYTHON_CMD="python3"
elif check_command python; then
    print_success "Python found"
    PYTHON_CMD="python"
else
    print_error "Python not found"
    exit 1
fi

# Step 4: Install dependencies
print_step "Step 4: Installing Dependencies"

$PYTHON_CMD -m pip install --upgrade pip > /dev/null 2>&1
$PYTHON_CMD -m pip install -q -r requirements.txt

if [ $? -eq 0 ]; then
    print_success "Dependencies installed"
else
    print_error "Failed to install dependencies"
    exit 1
fi

# Step 5: Run validation
print_step "Step 5: Running Pre-deployment Validation"

$PYTHON_CMD validate-deployment.py

if [ $? -ne 0 ]; then
    print_warning "Some validation checks failed - review above"
fi

# Step 6: Check for PDFs
print_step "Step 6: Checking PDF Files"

PDF_COUNT=$(find data/pdf -name "*.pdf" 2>/dev/null | wc -l)

if [ $PDF_COUNT -gt 0 ]; then
    print_success "Found $PDF_COUNT PDF file(s)"
else
    print_warning "No PDF files found in data/pdf/"
    print_warning "Add PDF files to data/pdf/ before starting the API"
fi

# Step 7: Deployment options
print_step "Step 7: Ready for Deployment"

echo ""
echo -e "${GREEN}Choose deployment method:${NC}"
echo ""
echo "1. Local Development (recommended for testing)"
echo "   Command: $PYTHON_CMD main.py"
echo ""
echo "2. Docker Compose (recommended for production)"
echo "   Command: docker-compose up -d"
echo ""
echo "3. Docker Manual Build"
echo "   Build:  docker build -t resume-rag-api:latest ."
echo "   Run:    docker run -p 8000:8000 resume-rag-api:latest"
echo ""
echo "4. Google Cloud Run"
echo "   See DEPLOYMENT.md for cloud deployment instructions"
echo ""
echo "5. AWS ECS/Fargate"
echo "   See DEPLOYMENT.md for cloud deployment instructions"
echo ""
echo "6. Kubernetes"
echo "   Command: kubectl apply -f k8s-deployment.yaml"
echo ""

# Auto-start option
read -p "Do you want to start with Docker Compose? (y/n) " -n 1 -r
echo

if [[ $REPLY =~ ^[Yy]$ ]]; then
    if check_command docker-compose; then
        print_step "Starting with Docker Compose..."
        docker-compose up -d
        print_success "Container started"
        print_success "API available at http://localhost:8000"
        print_success "Documentation at http://localhost:8000/docs"
        echo ""
        echo "Next steps:"
        echo "1. Wait 10-15 seconds for models to load"
        echo "2. Initialize: curl -X POST http://localhost:8000/initialize"
        echo "3. Test: curl http://localhost:8000/health"
    else
        print_error "Docker Compose not found"
        echo "Install from: https://docs.docker.com/compose/install/"
    fi
elif [[ $REPLY =~ ^[Nn]$ ]]; then
    echo ""
    echo "To start manually:"
    echo ""
    echo "For local development:"
    echo "  $PYTHON_CMD main.py"
    echo ""
    echo "For Docker Compose:"
    echo "  docker-compose up -d"
    echo ""
    echo "For more info, see README.md and DEPLOYMENT.md"
else
    echo "Invalid response"
fi

echo ""
print_success "Setup complete!"
echo ""
