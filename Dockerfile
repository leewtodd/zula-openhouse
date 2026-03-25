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

# Copy built frontend into server/static
COPY --from=builder /app/server/static ./server/static

# Copy server code
COPY server/ ./server/
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Expose port
EXPOSE 8001

# Run with gunicorn
CMD ["gunicorn", "--bind", "0.0.0.0:8001", "--workers", "2", "server.app:app"]
