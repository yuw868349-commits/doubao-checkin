FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY doubao_checkin ./doubao_checkin
COPY checkin.py ./
RUN pip install . \
    && useradd --create-home --uid 10001 app \
    && mkdir -p /data \
    && chown app:app /data

USER app
ENV DOUBAO_DATA_DIR=/data
VOLUME ["/data"]

ENTRYPOINT ["doubao-checkin"]
CMD ["run", "--json"]
