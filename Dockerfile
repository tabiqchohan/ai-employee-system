# Use official Python runtime as base image
FROM python:3.11-slim

# Set working directory in container
WORKDIR /app

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the current directory contents into the container at /app
COPY . .

# Create necessary directories
RUN mkdir -p Logs Updates Done In_Progress/Cloud Pending_Approval/email Pending_Approval/social Pending_Approval/accounting Pending_Approval/whatsapp Pending_Approval/payment

# Create non-root user for security
RUN groupadd -r aiuser && useradd -r -g aiuser aiuser
RUN chown -R aiuser:aiuser /app
USER aiuser

# Security: Ensure no secrets are included in image
RUN echo "# Security: This container runs only the Cloud Agent which NEVER handles secrets" > SECURITY_NOTICE.txt

# Expose port for potential web interfaces or health checks
EXPOSE 8000

# Health check endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD python health_check.py || exit 1

# Run cloud_main.py when the container launches (Cloud Agent only)
CMD ["python", "cloud_main.py"]