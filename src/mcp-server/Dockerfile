FROM python:3.12-slim-bookworm
# Debian security fixes released since the base image was built: the base tag is only rebuilt now and then,
# and CI's image scan fails on any HIGH or CRITICAL finding that has a fix (ADR-029).
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ ./app/
COPY fixtures/ ./fixtures/
COPY checks/ ./checks/
RUN useradd --create-home --uid 10001 appuser
USER 10001
EXPOSE 8000
CMD ["uvicorn", "--app-dir", "app", "main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
