# Stage 1: Python builder
FROM python:3.10-slim AS python-builder

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Stage 2: Node.js builder
FROM node:20-slim AS node-builder

WORKDIR /app

# Install Node.js dependencies
COPY package*.json ./
RUN npm ci --production

# Stage 3: Runtime
FROM python:3.10-slim AS runtime

WORKDIR /app

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy Python artifacts
COPY --from=python-builder /usr/local/lib/python3.10/site-packages /usr/local/lib/python3.10/site-packages
COPY --from=python-builder /app/src /app/src
COPY --from=python-builder /app/data /app/data
COPY --from=python-builder /app/requirements.txt /app/requirements.txt

# Copy Node.js artifacts
COPY --from=node-builder /app/node_modules /app/node_modules
COPY --from=node-builder /app/package*.json /app/
COPY --from=node-builder /app/tsconfig.json /app/
COPY --from=node-builder /app/src-ts /app/src-ts
COPY --from=node-builder /app/public /app/public

# Expose ports
EXPOSE 3000

# Environment variables
ENV PORT=3000
ENV HOST=0.0.0.0
ENV DATA_DIR=/app/data
ENV OUTPUT_DIR=/app/data
ENV LOG_LEVEL=info

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:${PORT}/health || exit 1

# Start script
CMD ["sh", "-c", "pip install -r requirements.txt && npx ts-node src-ts/web/server.ts"]
