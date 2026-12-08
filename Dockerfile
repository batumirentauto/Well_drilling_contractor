FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    AUTO_START=false

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends ca-certificates && \
    rm -rf /var/lib/apt/lists/*

RUN pip install --upgrade pip && \
    pip install aiohttp==3.13.5 loguru==0.7.3 pydantic==2.13.5 psycopg2-binary==2.9.10 openpyxl==3.1.5 pandas==2.3.3

COPY . .

RUN mkdir -p /app/data

EXPOSE 8080

CMD ["python", "web_server.py"]
