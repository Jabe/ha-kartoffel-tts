# Bewusst kein "ARG BUILD_FROM": Ältere Supervisor-Versionen setzen dort ein
# Alpine-Image ein, für das es keine onnxruntime-Wheels gibt.
FROM ghcr.io/home-assistant/base-debian:trixie-2026.11.1@sha256:a7e1db1748f4b3c2d5c01d680f5f85ab32bfd3a0d320d1a9647e6a74e049ed9e

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

WORKDIR /opt/kartoffel

COPY requirements.txt download_model.py model.sha256 ./

RUN \
    apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-venv ca-certificates \
    && python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir --only-binary=:all: -r requirements.txt \
    && /opt/venv/bin/python download_model.py model.sha256 model \
    && /opt/venv/bin/python -m compileall -q model \
    && rm -rf /var/lib/apt/lists/* download_model.py

ENV ORT_DISABLE_TELEMETRY=1 PYTHONUNBUFFERED=1

COPY NOTICE ./
COPY wyoming_kartoffel ./wyoming_kartoffel
COPY rootfs /

# Beim Kopieren über Samba geht das Ausführungsrecht verloren
RUN chmod +x /etc/s6-overlay/s6-rc.d/*/run /etc/s6-overlay/s6-rc.d/*/finish

HEALTHCHECK --start-period=2m --interval=60s --timeout=15s --retries=3 \
    CMD /opt/venv/bin/python -m wyoming_kartoffel.health_check

LABEL \
    org.opencontainers.image.title="Home Assistant Add-on: Kartoffel TTS" \
    org.opencontainers.image.source="https://github.com/Jabe/ha-kartoffel-tts" \
    org.opencontainers.image.licenses="Apache-2.0 AND CC-BY-4.0" \
    org.opencontainers.image.description="Deutsche Sprachausgabe mit Kartoffel-TinyVoca-Nano"
