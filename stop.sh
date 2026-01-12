#!/bin/bash

# Zerodha Integration API - Stop Script
# This script stops all Docker services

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
    print_message "$BLUE" "  Stopping Zerodha Integration API"
    print_message "$BLUE" "=================================================="
    echo ""
}

# Stop services
stop_services() {
    print_message "$YELLOW" "🛑 Stopping services..."
    
    # Use docker compose (new) or docker-compose (old)
    if docker compose version &> /dev/null; then
        docker compose down
    else
        docker-compose down
    fi
    
    print_message "$GREEN" "✅ Services stopped successfully!"
}

# Stop and remove volumes
stop_with_volumes() {
    print_message "$YELLOW" "🛑 Stopping services and removing volumes..."
    print_message "$RED" "⚠️  This will delete all data in MongoDB and Redis!"
    
    read -p "$(echo -e ${YELLOW}Are you sure? [y/N]: ${NC})" -n 1 -r
    echo
    
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        if docker compose version &> /dev/null; then
            docker compose down -v
        else
            docker-compose down -v
        fi
        print_message "$GREEN" "✅ Services and volumes removed successfully!"
    else
        print_message "$YELLOW" "❌ Operation cancelled"
    fi
}

# Main function
main() {
    print_header
    
    # Ask user what to do
    echo "What would you like to do?"
    echo "1) Stop services (keep data)"
    echo "2) Stop services and remove all data"
    echo "3) Cancel"
    echo ""
    read -p "Enter your choice [1-3]: " choice
    
    case $choice in
        1)
            stop_services
            ;;
        2)
            stop_with_volumes
            ;;
        3)
            print_message "$YELLOW" "Operation cancelled"
            exit 0
            ;;
        *)
            print_message "$RED" "Invalid choice!"
            exit 1
            ;;
    esac
    
    echo ""
    print_message "$GREEN" "Done!"
    echo ""
}

# Run main function
main

