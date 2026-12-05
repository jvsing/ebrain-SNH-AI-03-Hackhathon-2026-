# One process serves web, sign-in routes and API (SCR-024 D-64).
FROM node:24.23.0-alpine AS frontend
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend ./
COPY ebrain/web/mesh/frontend /build/ebrain/web/mesh/frontend
RUN npm run build

FROM python:3.12-slim

ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONUNBUFFERED=1 MALLOC_ARENA_MAX=2
WORKDIR /app

# The lock pins every dependency, direct and transitive, with hashes (scripts/lock.py).
COPY requirements.lock .
RUN pip install --require-hashes -r requirements.lock

COPY ebrain ebrain
COPY .streamlit .streamlit
COPY --from=frontend /build/frontend/dist /app/frontend-dist
# Compile now so the 0.1-CPU free instance does not do it on every cold start.
RUN python -m compileall -q ebrain /usr/local/lib/python3.12/site-packages > /dev/null || true

RUN useradd --system --create-home app
USER app

ENV PORT=10000 EBRAIN_UI_DIST=/app/frontend-dist
EXPOSE 10000
# --no-access-log: sign-in callback addresses carry one-time codes.
CMD ["sh", "-c", "exec uvicorn ebrain.server:app --host 0.0.0.0 --port ${PORT} --no-access-log"]
