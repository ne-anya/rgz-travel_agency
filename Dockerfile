FROM python:3.12 AS builder

WORKDIR /build

COPY requirements.txt .

RUN python -m venv /opt/venv

RUN /opt/venv/bin/pip install --no-cache-dir \
    -r requirements.txt


FROM python:3.12-slim AS runtime

ENV PATH="/opt/venv/bin:$PATH"
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /project

COPY --from=builder /opt/venv /opt/venv

COPY app/ app/
COPY scripts/ scripts/

RUN useradd --create-home --uid 10001 --user-group appuser

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s \
    --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).close()"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]