#!/bin/bash

# Odoo Community Deployment Script
# Deploys Odoo with HTTPS, automatic backups, and health monitoring

set -e  # Exit on any error

# Configuration
ODOO_VERSION="17.0"  # Latest stable community version
ODOO_USER="odoo"
ODOO_PASSWORD="auto-generated"  # Will be generated
ODOO_MASTER_PASSWORD="auto-generated"  # Will be generated
ODOO_PORT="8069"
ODOO_LONGPOLLING_PORT="8072"
POSTGRES_PASSWORD="auto-generated"  # Will be generated
DOMAIN_NAME=""  # Will be prompted
SSL_EMAIL=""  # Will be prompted

# Logging function
log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a /var/log/odoo-deploy.log
}

# Function to check if running as root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        log "ERROR: This script must be run as root"
        exit 1
    fi
}

# Function to generate random password
generate_password() {
    openssl rand -base64 32 | tr -d "=+/" | cut -c1-16
}

# Function to install system dependencies
install_dependencies() {
    log "Installing system dependencies..."

    # Update package list
    apt-get update

    # Install required packages
    apt-get install -y wget curl git python3-pip python3-dev python3-wheel python3-setuptools python3-cffi \
        python3-venv python3-lxml python3-qrcode python3-renderpm python3-zeep \
        build-essential libxml2-dev libxslt1-dev libldap2-dev libsasl2-dev libssl-dev \
        libjpeg-dev libpng-dev libfreetype6-dev liblcms2-dev libwebp-dev \
        postgresql postgresql-contrib pgadmin4 nginx certbot python3-certbot-nginx \
        supervisor cron logrotate ufw fail2ban

    log "System dependencies installed"
}

# Function to configure firewall
configure_firewall() {
    log "Configuring firewall..."

    # Allow SSH (22), HTTP (80), HTTPS (443)
    ufw allow 22/tcp
    ufw allow 80/tcp
    ufw allow 443/tcp
    ufw allow ${ODOO_PORT}/tcp
    ufw allow ${ODOO_LONGPOLLING_PORT}/tcp

    # Enable firewall
    ufw --force enable

    log "Firewall configured"
}

# Function to setup PostgreSQL
setup_postgresql() {
    log "Setting up PostgreSQL..."

    # Generate PostgreSQL password
    POSTGRES_PASSWORD=$(generate_password)

    # Create Odoo database user
    sudo -u postgres createuser -s $ODOO_USER 2>/dev/null || true
    sudo -u postgres psql -c "ALTER USER $ODOO_USER WITH PASSWORD '$POSTGRES_PASSWORD';"

    # Create a default database for Odoo
    sudo -u postgres createdb $ODOO_USER -O $ODOO_USER

    log "PostgreSQL setup complete"
}

# Function to setup Odoo user
setup_odoo_user() {
    log "Setting up Odoo user..."

    # Create Odoo system user
    if ! id "$ODOO_USER" &>/dev/null; then
        useradd -m -U -d /opt/odoo -s /bin/bash $ODOO_USER
        log "Created user $ODOO_USER"
    else
        log "User $ODOO_USER already exists"
    fi

    # Create necessary directories
    mkdir -p /opt/odoo/odoo-server
    mkdir -p /opt/odoo/extra-addons
    mkdir -p /opt/odoo/filestore
    mkdir -p /var/log/odoo

    # Set proper permissions
    chown -R $ODOO_USER:$ODOO_USER /opt/odoo
    chown -R $ODOO_USER:$ODOO_USER /var/log/odoo

    log "Odoo user setup complete"
}

# Function to install Odoo
install_odoo() {
    log "Installing Odoo Community Edition..."

    # Switch to Odoo user
    sudo -u $ODOO_USER bash << 'EOF'
    cd /opt/odoo

    # Clone Odoo from GitHub
    if [ ! -d "odoo-server" ] || [ -z "$(ls -A odoo-server)" ]; then
        git clone https://www.github.com/odoo/odoo --depth 1 --branch $ODOO_VERSION odoo-server
    fi

    cd odoo-server

    # Install Python dependencies
    python3 -m pip install --user -r requirements.txt
EOF

    log "Odoo installed"
}

# Function to generate Odoo configuration
generate_odoo_config() {
    log "Generating Odoo configuration..."

    # Generate master password
    ODOO_MASTER_PASSWORD=$(generate_password)

    # Create Odoo configuration file
    cat > /etc/odoo.conf << EOF
[options]
; This is the password that allows database operations:
admin_passwd = $ODOO_MASTER_PASSWORD
db_host = False
db_port = False
db_user = $ODOO_USER
db_password = $POSTGRES_PASSWORD
addons_path = /opt/odoo/odoo-server/addons,/opt/odoo/extra-addons
data_dir = /opt/odoo/filestore
logfile = /var/log/odoo/odoo-server.log
log_level = info
xmlrpc_port = $ODOO_PORT
longpolling_port = $ODOO_LONGPOLLING_PORT
EOF

    # Set proper permissions
    chown $ODOO_USER:$ODOO_USER /etc/odoo.conf
    chmod 640 /etc/odoo.conf

    log "Odoo configuration generated"
}

# Function to setup systemd service
setup_systemd_service() {
    log "Setting up Odoo systemd service..."

    cat > /etc/systemd/system/odoo.service << EOF
[Unit]
Description=Odoo Server
After=postgresql.service
Requires=postgresql.service

[Service]
Type=forking
User=$ODOO_USER
Group=$ODOO_USER
ExecStart=/opt/odoo/odoo-server/odoo-bin -c /etc/odoo.conf
ExecStop=/bin/kill -TERM \$MAINPID
PIDFile=/var/run/odoo.pid
Restart=on-failure
RestartSec=10
TimeoutStopSec=300

[Install]
WantedBy=multi-user.target
EOF

    # Reload systemd
    systemctl daemon-reload

    # Enable and start Odoo service
    systemctl enable odoo
    systemctl start odoo

    log "Odoo systemd service configured"
}

# Function to setup Nginx with SSL
setup_nginx_ssl() {
    log "Setting up Nginx with SSL..."

    # Prompt for domain name if not provided
    if [ -z "$DOMAIN_NAME" ]; then
        read -p "Enter your domain name (e.g., odoo.yourdomain.com): " DOMAIN_NAME
    fi

    if [ -z "$SSL_EMAIL" ]; then
        read -p "Enter your email for SSL certificate: " SSL_EMAIL
    fi

    # Create Nginx configuration for Odoo
    cat > /etc/nginx/sites-available/odoo << EOF
upstream odoo {
    server 127.0.0.1:$ODOO_PORT;
}

upstream odoo-chat {
    server 127.0.0.1:$ODOO_LONGPOLLING_PORT;
}

server {
    listen 80;
    server_name $DOMAIN_NAME;
    # Redirect all HTTP to HTTPS
    return 301 https://\$server_name\$request_uri;
}

server {
    listen 443 ssl http2;
    server_name $DOMAIN_NAME;

    ssl_certificate /etc/letsencrypt/live/$DOMAIN_NAME/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/$DOMAIN_NAME/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;

    # Add Headers for odoo proxy mode
    proxy_set_header X-Forwarded-Host \$host;
    proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto \$scheme;
    proxy_set_header X-Real-IP \$remote_addr;

    # Trucos de seguridad
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Content-Security-Policy "frame-ancestors 'self'" always;

    # limit number of connections
    limit_conn_zone \$binary_remote_addr zone=per_ip:10m;
    limit_conn per_ip 20;

    # log
    access_log /var/log/nginx/odoo.access.log;
    error_log /var/log/nginx/odoo.error.log;

    # Response time
    proxy_read_timeout 720s;
    proxy_send_timeout 720s;
    proxy_connect_timeout 720s;

    # cache some static data in memory for 60mins.
    location ~* /web/static/ {
        proxy_cache_valid 200 60m;
        proxy_buffering on;
        expires 60m;
        add_header Cache-Control "public, immutable";
        proxy_pass http://odoo;
    }

    location /longpolling {
        proxy_pass http://odoo-chat;
    }

    location / {
        proxy_redirect off;
        proxy_pass http://odoo;
    }
}
EOF

    # Enable the site
    ln -sf /etc/nginx/sites-available/odoo /etc/nginx/sites-enabled/odoo
    rm -f /etc/nginx/sites-enabled/default

    # Test Nginx configuration
    nginx -t

    # Obtain SSL certificate using certbot
    certbot --nginx -d $DOMAIN_NAME --non-interactive --agree-tos -m $SSL_EMAIL

    # Restart Nginx
    systemctl restart nginx

    log "Nginx with SSL configured"
}

# Function to setup automatic backups
setup_backups() {
    log "Setting up automatic backups..."

    # Create backup directory
    mkdir -p /opt/odoo/backups
    chown -R $ODOO_USER:$ODOO_USER /opt/odoo/backups

    # Create backup script
    cat > /opt/odoo/backup_odoo.sh << 'EOF'
#!/bin/bash

# Odoo backup script
BACKUP_DIR="/opt/odoo/backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="odoo_backup_$DATE.sql"

# Create backup of database
sudo -u postgres pg_dump $ODOO_USER > $BACKUP_DIR/$BACKUP_NAME

# Compress the backup
gzip $BACKUP_DIR/$BACKUP_NAME

# Remove backups older than 7 days
find $BACKUP_DIR -name "*.sql.gz" -mtime +7 -delete

echo "Backup completed: $BACKUP_NAME.gz"
EOF

    # Make backup script executable
    chmod +x /opt/odoo/backup_odoo.sh
    chown $ODOO_USER:$ODOO_USER /opt/odoo/backup_odoo.sh

    # Add to crontab for daily backup at 2 AM
    echo "0 2 * * * /opt/odoo/backup_odoo.sh >> /var/log/odoo/backup.log 2>&1" | crontab -

    log "Automatic backups configured (daily at 2 AM)"
}

# Function to setup health monitoring
setup_health_monitoring() {
    log "Setting up health monitoring..."

    # Create monitoring script
    cat > /opt/odoo/monitor_odoo.sh << 'EOF'
#!/bin/bash

# Odoo health monitoring script
ODOO_STATUS=$(systemctl is-active odoo 2>/dev/null)

if [ "$ODOO_STATUS" != "active" ]; then
    echo "$(date): Odoo service is not running, attempting restart" | tee -a /var/log/odoo/monitoring.log
    systemctl start odoo 2>> /var/log/odoo/monitoring.log

    # Check if restart was successful
    ODOO_STATUS_AFTER=$(systemctl is-active odoo 2>/dev/null)
    if [ "$ODOO_STATUS_AFTER" != "active" ]; then
        echo "$(date): Failed to restart Odoo service" | tee -a /var/log/odoo/monitoring.log
    else
        echo "$(date): Successfully restarted Odoo service" | tee -a /var/log/odoo/monitoring.log
    fi
fi

# Check if PostgreSQL is running
PG_STATUS=$(systemctl is-active postgresql 2>/dev/null)
if [ "$PG_STATUS" != "active" ]; then
    echo "$(date): PostgreSQL service is not running" | tee -a /var/log/odoo/monitoring.log
fi

# Check disk space
DISK_USAGE=$(df /opt/odoo | awk 'NR==2 {print $5}' | sed 's/%//g')
if [ "$DISK_USAGE" -gt 85 ]; then
    echo "$(date): Disk usage is ${DISK_USAGE}%, consider cleanup" | tee -a /var/log/odoo/monitoring.log
fi

# Check memory usage
MEM_USAGE=$(free | awk 'NR==2{printf "%.0f", $3*100/$2 }')
if [ "$MEM_USAGE" -gt 85 ]; then
    echo "$(date): Memory usage is ${MEM_USAGE}%" | tee -a /var/log/odoo/monitoring.log
fi
EOF

    # Make monitoring script executable
    chmod +x /opt/odoo/monitor_odoo.sh
    chown $ODOO_USER:$ODOO_USER /opt/odoo/monitor_odoo.sh

    # Add to crontab for monitoring every 5 minutes
    echo "*/5 * * * * /opt/odoo/monitor_odoo.sh >> /var/log/odoo/monitoring.log 2>&1" | crontab -u $ODOO_USER -

    log "Health monitoring configured (every 5 minutes)"
}

# Function to setup log rotation
setup_log_rotation() {
    log "Setting up log rotation..."

    cat > /etc/logrotate.d/odoo << 'EOF'
/var/log/odoo/*.log {
    daily
    missingok
    rotate 52
    compress
    delaycompress
    notifempty
    create 640 odoo odoo
    postrotate
        systemctl reload odoo > /dev/null 2>&1 || true
    endscript
}
EOF

    log "Log rotation configured"
}

# Function to display configuration summary
display_summary() {
    log "Installation completed! Here's your configuration summary:"

    echo ""
    echo "==================================="
    echo "ODOO COMMUNITY SERVER CONFIGURATION"
    echo "==================================="
    echo "Domain: https://$DOMAIN_NAME"
    echo "Odoo Port: $ODOO_PORT"
    echo "Master Password: $ODOO_MASTER_PASSWORD"
    echo "Database User: $ODOO_USER"
    echo "Database Password: $POSTGRES_PASSWORD"
    echo ""
    echo "ACCESS:"
    echo "- Web Interface: https://$DOMAIN_NAME"
    echo "- Admin Interface: Use Master Password when prompted"
    echo ""
    echo "SECURITY:"
    echo "- HTTPS is enabled with Let's Encrypt certificate"
    echo "- Firewall restricts access to necessary ports only"
    echo "- Database credentials are stored securely"
    echo ""
    echo "MAINTENANCE:"
    echo "- Daily backups at 2 AM in /opt/odoo/backups/"
    echo "- Health monitoring every 5 minutes"
    echo "- Log rotation configured"
    echo "==================================="
    echo ""
}

# Main installation function
main() {
    log "Starting Odoo Community deployment..."

    check_root
    install_dependencies
    configure_firewall
    setup_postgresql
    setup_odoo_user
    install_odoo
    generate_odoo_config
    setup_systemd_service
    setup_nginx_ssl
    setup_backups
    setup_health_monitoring
    setup_log_rotation
    display_summary

    log "Odoo Community deployment completed successfully!"
}

# Run main function
main "$@"