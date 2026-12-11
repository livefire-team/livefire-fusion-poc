FROM python:3.12-slim-bookworm
LABEL org.opencontainers.image.source="https://github.com/livefire-team/livefire-fusion-poc"
# Microsoft ODBC Driver 18 for SQL Server, needed by pyodbc for the drill-row cleanup.
# The Microsoft package signing key is checked against its published fingerprint before it is trusted;
# the build fails if it does not match. curl and gnupg are only needed here and are purged afterwards
# (ca-certificates stays: the ODBC driver uses the system CA store for TLS to Azure SQL).
# Debian security fixes released since the base image was built: the base tag is only rebuilt now and then,
# and CI's image scan fails on any HIGH or CRITICAL finding that has a fix (ADR-029).
ARG MS_SIGNING_FINGERPRINT=BC528686B50D79E339D3721CEB3E94ADBE1229CF
RUN set -eu \
 && apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y --no-install-recommends \
 && apt-get install -y --no-install-recommends curl ca-certificates gnupg \
 && export GNUPGHOME="$(mktemp -d)" \
 && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc -o /tmp/microsoft.asc \
 && gpg --batch --show-keys /tmp/microsoft.asc \
 && gpg --batch --show-keys --with-colons /tmp/microsoft.asc > /tmp/microsoft.keys \
 && npub="$(grep -c '^pub:' /tmp/microsoft.keys)" \
 && fpr="$(awk -F: '$1 == "fpr" { print $10; exit }' /tmp/microsoft.keys)" \
 && echo "microsoft.asc: $npub key(s), primary fingerprint $fpr" \
 && if [ "$npub" != "1" ] || [ "$fpr" != "$MS_SIGNING_FINGERPRINT" ]; then \
      echo "ERROR: Microsoft signing key fingerprint mismatch (expected $MS_SIGNING_FINGERPRINT)" >&2; exit 1; \
    fi \
 && gpg --batch --dearmor -o /usr/share/keyrings/microsoft-prod.gpg /tmp/microsoft.asc \
 && curl -fsSL https://packages.microsoft.com/config/debian/12/prod.list -o /etc/apt/sources.list.d/mssql-release.list \
 && apt-get update \
 && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
 && apt-get purge -y --auto-remove curl gnupg \
 && dpkg -s msodbcsql18 > /dev/null \
 && rm -rf "$GNUPGHOME" /tmp/microsoft.asc /tmp/microsoft.keys /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY ops/ ./ops/
ARG GIT_SHA=unknown
ENV OPS_VERSION=$GIT_SHA PYTHONUNBUFFERED=1
RUN useradd --create-home --uid 10001 appuser
USER 10001
EXPOSE 8080
CMD ["uvicorn", "ops.main:app", "--host", "0.0.0.0", "--port", "8080"]
