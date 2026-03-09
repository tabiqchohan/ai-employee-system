#!/bin/bash

# Deployment script for AI Employee system on Cloud VM
# Supports Oracle Cloud Free VM and AWS EC2

set -e  # Exit on any error

# Configuration
APP_NAME="ai-employee"
APP_DIR="/opt/ai-employee"
SERVICE_NAME="ai-employee-cloud"
LOG_FILE="/var/log/ai-employee-deploy.log"

# Function to log messages
log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a $LOG_FILE
}

# Function to check if running as root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        log "ERROR: This script must be run as root"
        exit 1
    fi
}

# Function to detect cloud provider
detect_cloud_provider() {
    log "Detecting cloud provider..."

    # Check for Oracle Cloud
    if curl -sf http://169.254.169.254/opc/v1/instance/ 2>/dev/null; then
        CLOUD_PROVIDER="Oracle"
        log "Cloud provider: Oracle Cloud"
    # Check for AWS
    elif curl -sf http://169.254.169.254/latest/meta-data/instance-id 2>/dev/null; then
        CLOUD_PROVIDER="AWS"
        log "Cloud provider: AWS EC2"
    else
        CLOUD_PROVIDER="Unknown"
        log "Cloud provider: Unknown (proceeding with generic setup)"
    fi
}

# Function to install system dependencies
install_dependencies() {
    log "Installing system dependencies..."

    # Update package list
    if command -v apt-get &> /dev/null; then
        apt-get update
        apt-get install -y python3 python3-pip python3-venv git curl wget sudo systemd
    elif command -v yum &> /dev/null; then
        yum update -y
        yum install -y python3 python3-pip git curl wget sudo systemd
    elif command -v dnf &> /dev/null; then
        dnf update -y
        dnf install -y python3 python3-pip git curl wget sudo systemd
    else
        log "ERROR: Unsupported package manager"
        exit 1
    fi

    # Install pip packages
    pip3 install --upgrade pip
    pip3 install psutil requests flask PyYAML
}

# Function to create application user
create_app_user() {
    log "Creating application user..."

    # Create aiuser if it doesn't exist
    if ! id "aiuser" &>/dev/null; then
        useradd -r -s /bin/bash -m -d /home/aiuser aiuser
        log "Created user aiuser"
    else
        log "User aiuser already exists"
    fi
}

# Function to setup application directory
setup_app_dir() {
    log "Setting up application directory..."

    # Create application directory
    mkdir -p $APP_DIR
    chown aiuser:aiuser $APP_DIR

    # Copy application files
    cp -r /tmp/ai-employee/* $APP_DIR/
    chown -R aiuser:aiuser $APP_DIR

    # Create necessary directories
    mkdir -p $APP_DIR/{Logs,Updates,Done,In_Progress/Cloud,Pending_Approval/{email,social,accounting}}
    chown -R aiuser:aiuser $APP_DIR/{Logs,Updates,Done,In_Progress,Pending_Approval}
}

# Function to setup systemd service
setup_systemd_service() {
    log "Setting up systemd service..."

    # Copy service file
    cp $APP_DIR/ai-employee-cloud.service /etc/systemd/system/

    # Reload systemd
    systemctl daemon-reload

    # Enable and start the service
    systemctl enable $SERVICE_NAME
    systemctl start $SERVICE_NAME

    # Check service status
    if systemctl is-active --quiet $SERVICE_NAME; then
        log "Service $SERVICE_NAME is running"
    else
        log "ERROR: Service $SERVICE_NAME failed to start"
        systemctl status $SERVICE_NAME --no-pager -l
        exit 1
    fi
}

# Function to setup monitoring
setup_monitoring() {
    log "Setting up monitoring..."

    # Create monitoring script
    cp $APP_DIR/monitoring.py /usr/local/bin/ai-employee-monitor
    chmod +x /usr/local/bin/ai-employee-monitor

    # Create monitoring service
    cat > /etc/systemd/system/ai-employee-monitor.service << EOF
[Unit]
Description=AI Employee Health Monitor
After=network.target

[Service]
Type=oneshot
User=root
ExecStart=/usr/bin/python3 /usr/local/bin/ai-employee-monitor
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

    # Create monitoring timer
    cat > /etc/systemd/system/ai-employee-monitor.timer << EOF
[Unit]
Description=Run AI Employee monitor every 5 minutes
Requires=ai-employee-monitor.service

[Timer]
OnBootSec=1min
OnUnitActiveSec=5min

[Install]
WantedBy=timers.target
EOF

    # Enable and start the monitoring timer
    systemctl daemon-reload
    systemctl enable ai-employee-monitor.timer
    systemctl start ai-employee-monitor.timer
}

# Function to setup HTTPS with Let's Encrypt (optional)
setup_https() {
    log "Setting up HTTPS with Let's Encrypt..."

    if command -v snap &> /dev/null; then
        snap install --classic certbot
    elif command -v apt-get &> /dev/null; then
        apt-get install -y certbot
    elif command -v yum &> /dev/null; then
        yum install -y certbot
    fi

    # Get domain from user (optional)
    read -p "Enter domain name for HTTPS (or press Enter to skip): " domain
    if [ ! -z "$domain" ]; then
        log "Setting up HTTPS for domain: $domain"
        # This would typically involve additional configuration depending on the application
        certbot --nginx -d $domain --non-interactive --agree-tos --email webmaster@$domain || true
    else
        log "Skipping HTTPS setup"
    fi
}

# Main deployment function
main() {
    log "Starting deployment of AI Employee system..."

    check_root
    detect_cloud_provider
    install_dependencies
    create_app_user
    setup_app_dir
    setup_systemd_service
    setup_monitoring
    setup_https

    log "AI Employee system deployment completed successfully!"
    log "Service status:"
    systemctl status $SERVICE_NAME --no-pager -l

    log "Monitoring status:"
    systemctl status ai-employee-monitor.timer --no-pager -l
}

# Run main function
main "$@"