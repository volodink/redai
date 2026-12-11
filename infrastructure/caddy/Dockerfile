FROM node:22-alpine AS frontend
WORKDIR /app
COPY frontend/package*.json ./
RUN if [ -f package-lock.json ]; then npm ci --no-audit --no-fund; else npm install --no-audit --no-fund; fi
COPY frontend/ ./
RUN npm run build
FROM caddy:2.11.9-alpine
COPY --from=frontend /app/dist /srv
COPY infrastructure/caddy/Caddyfile /etc/caddy/Caddyfile
