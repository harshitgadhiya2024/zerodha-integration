#!/bin/bash

# Zerodha Integration API - Quick Start Script
# This script helps you quickly start the application with Docker

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Print colored message
print_message() {
    color=$1
    message=$2
    echo -e "${color}${message}${NC}"
}

# Print header
print_header() {
    echo ""
    print_message "$BLUE" "=================================================="
    print_message "$BLUE" "  Zerodha Multi-User Integration API"
    print_message "$BLUE" "=================================================="
    echo ""
}

# Check if Docker is installed
check_docker() {
    if ! command -v docker &> /dev/null; then
        print_message "$RED" "❌ Docker is not installed!"
        print_message "$YELLOW" "Please install Docker from: https://docs.docker.com/get-docker/"
        exit 1
    fi
    print_message "$GREEN" "✅ Docker is installed"
}

# Check if Docker Compose is installed
check_docker_compose() {
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        print_message "$RED" "❌ Docker Compose is not installed!"
        print_message "$YELLOW" "Please install Docker Compose from: https://docs.docker.com/compose/install/"
        exit 1
    fi
    print_message "$GREEN" "✅ Docker Compose is installed"
}

# Check if .env file exists
check_env_file() {
    if [ ! -f .env ]; then
        print_message "$YELLOW" "⚠️  .env file not found!"
        print_message "$YELLOW" "Creating .env from .env.example..."
        
        if [ -f .env.example ]; then
            cp .env.example .env
            print_message "$GREEN" "✅ .env file created"
            print_message "$YELLOW" "⚠️  Please edit .env file with your credentials before starting!"
            print_message "$YELLOW" "Run: nano .env"
            exit 1
        else
            print_message "$RED" "❌ .env.example file not found!"
            exit 1
        fi
    fi
    print_message "$GREEN" "✅ .env file exists"
}

# Start services
start_services() {
    print_message "$BLUE" "🚀 Starting services..."
    
    # Use docker compose (new) or docker-compose (old)
    if docker compose version &> /dev/null; then
        docker compose up -d
    else
        docker-compose up -d
    fi
    
    print_message "$GREEN" "✅ Services started successfully!"
}

# Show service status
show_status() {
    echo ""
    print_message "$BLUE" "📊 Service Status:"
    
    if docker compose version &> /dev/null; then
        docker compose ps
    else
        docker-compose ps
    fi
}

# Show logs
show_logs() {
    echo ""
    print_message "$BLUE" "📝 Showing logs (Press Ctrl+C to exit)..."
    echo ""
    
    if docker compose version &> /dev/null; then
        docker compose logs -f
    else
        docker-compose logs -f
    fi
}

# Show access information
show_access_info() {
    echo ""
    print_message "$GREEN" "=================================================="
    print_message "$GREEN" "  🎉 Application is running!"
    print_message "$GREEN" "=================================================="
    echo ""
    print_message "$BLUE" "📍 Access URLs:"
    print_message "$YELLOW" "   API:              http://localhost:8000"
    print_message "$YELLOW" "   Interactive Docs: http://localhost:8000/docs"
    print_message "$YELLOW" "   ReDoc:            http://localhost:8000/redoc"
    print_message "$YELLOW" "   Health Check:     http://localhost:8000/health"
    echo ""
    print_message "$BLUE" "📊 Database URLs:"
    print_message "$YELLOW" "   MongoDB:          mongodb://localhost:27017"
    print_message "$YELLOW" "   Redis:            redis://localhost:6379"
    echo ""
    print_message "$BLUE" "🔧 Useful Commands:"
    print_message "$YELLOW" "   View logs:        docker-compose logs -f"
    print_message "$YELLOW" "   Stop services:    docker-compose down"
    print_message "$YELLOW" "   Restart:          docker-compose restart"
    print_message "$YELLOW" "   View status:      docker-compose ps"
    echo ""
}

# Main function
main() {
    print_header
    
    # Check prerequisites
    check_docker
    check_docker_compose
    check_env_file
    
    echo ""
    
    # Start services
    start_services
    
    # Wait a bit for services to start
    print_message "$YELLOW" "⏳ Waiting for services to be ready..."
    sleep 5
    
    # Show status
    show_status
    
    # Show access information
    show_access_info
    
    # Ask if user wants to see logs
    read -p "$(echo -e ${YELLOW}Do you want to view logs? [y/N]: ${NC})" -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        show_logs
    fi
}

# Run main function
main

