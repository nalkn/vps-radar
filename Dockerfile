FROM python:3.14-slim

ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright

RUN apt-get update \
    && apt-get install -y --no-install-recommends libatomic1 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd -m app
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && python -m playwright install-deps chromium \
    && python -m playwright install chromium \
    && chown -R app:app /opt/playwright

COPY monitor.py .
RUN chown -R app:app /app
USER app

CMD ["python", "monitor.py"]
