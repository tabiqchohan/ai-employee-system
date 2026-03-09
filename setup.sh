#!/bin/bash

# Complete setup script for AI Employee system (Platinum Tier)
# This script will work for both local development and cloud deployment

set -e  # Exit on any error

# Configuration
APP_NAME="ai-employee"
APP_DIR="$(pwd)"
LOG_FILE="setup.log"

# Function to log messages
log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a $LOG_FILE
}

# Function to check if running as root (for system service setup)
check_root() {
    if [[ $EUID -eq 0 ]]; then
        IS_ROOT=true
    else
        IS_ROOT=false
    fi
}

# Function to install Python dependencies
install_python_deps() {
    log "Installing Python dependencies..."

    # Check if pip is available
    if ! command -v pip3 &> /dev/null; then
        log "ERROR: pip3 is not available"
        exit 1
    fi

    # Install packages from requirements.txt
    pip3 install -r requirements.txt

    log "Python dependencies installed successfully"
}

# Function to create necessary directories
setup_directories() {
    log "Setting up directory structure..."

    mkdir -p Logs Updates Done
    mkdir -p "In_Progress/cloud" "In_Progress/local"
    mkdir -p "Pending_Approval/email" "Pending_Approval/social" "Pending_Approval/accounting"
    mkdir -p "Needs_Action" "Plans" "Reports"

    log "Directory structure created"
}

# Function to run the cloud agent (for testing)
run_cloud_agent() {
    log "Starting Cloud Agent..."
    python3 cloud_main.py
}

# Function to run the local agent (for testing)
run_local_agent() {
    log "Starting Local Agent..."
    python3 local_main.py
}

# Function to create systemd service (if running as root)
create_systemd_service() {
    if [ "$IS_ROOT" = true ]; then
        log "Creating systemd service..."

        # Copy service file to system location
        cp ai-employee-cloud.service /etc/systemd/system/

        # Reload systemd
        systemctl daemon-reload

        # Enable and start the service
        systemctl enable ai-employee-cloud
        systemctl start ai-employee-cloud

        log "Systemd service created and started"
    else
        log "Skipping systemd service creation (not running as root)"
        log "To create systemd service, run this script with sudo"
    fi
}

# Main setup function
main() {
    log "Starting AI Employee system setup..."

    check_root
    setup_directories
    install_python_deps

    # Ask user what they want to do
    echo ""
    echo "Setup completed! What would you like to do next?"
    echo "1. Run Cloud Agent (for 24/7 operation)"
    echo "2. Run Local Agent (for task approval/execution)"
    echo "3. Setup as systemd service (requires root)"
    echo "4. Both Cloud and Local Agents"
    echo "5. Exit"

    read -p "Enter your choice (1-5): " choice

    case $choice in
        1)
            run_cloud_agent
            ;;
        2)
            run_local_agent
            ;;
        3)
            if [ "$IS_ROOT" = true ]; then
                create_systemd_service
                systemctl status ai-employee-cloud
            else
                log "Error: This option requires running with sudo"
            fi
            ;;
        4)
            log "Running both agents in background (in real deployment, run as services)"
            log "Starting cloud agent in background..."
            python3 cloud_main.py &
            CLOUD_PID=$!
            log "Cloud agent started with PID $CLOUD_PID"

            log "Starting local agent..."
            python3 local_main.py

            # Kill cloud agent when local agent exits
            kill $CLOUD_PID 2>/dev/null || true
            ;;
        *)
            log "Setup completed. See DEPLOYMENT.md for detailed instructions."
            ;;
    esac
}

# Run main function
main "$@"