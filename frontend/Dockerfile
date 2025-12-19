# frontend/Dockerfile
FROM nginx:alpine

# Install envsubst for environment variable substitution
RUN apk add --no-cache gettext

# Copy the static files to nginx
COPY . /usr/share/nginx/html

# Copy nginx configuration template
COPY nginx.conf.template /etc/nginx/nginx.conf.template

# Copy startup script
COPY start.sh /start.sh
RUN chmod +x /start.sh

# Expose port (will be set by Cloud Run)
EXPOSE 8080

# Start with our script
CMD ["/start.sh"]