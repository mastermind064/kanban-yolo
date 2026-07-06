FROM node:24-bookworm-slim AS frontend-build

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm config set strict-ssl false && npm ci --no-audit

COPY frontend ./
RUN npm run build

FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

WORKDIR /app

ENV UV_LINK_MODE=copy
ENV UV_NATIVE_TLS=true
ENV PATH="/app/backend/.venv/bin:$PATH"

COPY backend/pyproject.toml backend/uv.lock ./backend/
WORKDIR /app/backend
RUN uv --native-tls sync --no-dev --frozen \
    --allow-insecure-host pypi.org \
    --allow-insecure-host files.pythonhosted.org

COPY backend /app/backend
COPY --from=frontend-build /app/frontend/out /app/frontend/out

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
