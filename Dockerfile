# Multi-stage build for Zula Open House

# Stage 1: Build frontend with Node
FROM node:18-alpine AS builder
WORKDIR /app/client
COPY client/package*.json ./
RUN npm install
COPY client/ .
RUN npm run build

# Stage 2: Python runtime
FROM python:3.11-slim
WORKDIR /app

# Copy server code
COPY server/ ./server/
COPY requirements.txt .
COPY wsgi.py .
COPY manage.py .
COPY run.py .

# Copy built frontend into server/static
COPY --from=builder /app/client/dist ./server/static/

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Expose port
EXPOSE 8080

# Run with gunicorn (single worker required for SQLite)
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "1", "--timeout", "120", "wsgi:app"]
