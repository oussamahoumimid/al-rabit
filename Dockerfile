# --- Stage 1: build the Svelte client into static files ---
FROM node:22-slim AS client
WORKDIR /client
COPY client/package.json client/package-lock.json ./
RUN npm ci
COPY client/ ./
RUN npm run build

# --- Stage 2: Python server that also serves the built client ---
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY server/requirements.txt server/requirements.txt
RUN pip install --no-cache-dir -r server/requirements.txt
COPY server/ server/
COPY data/ data/
COPY --from=client /client/dist client/dist
EXPOSE 8000
# Render provides $PORT. --proxy-headers makes https detection work behind Render's proxy.
CMD uvicorn app.main:app --app-dir server --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips="*"
