FROM debian:trixie-slim
ENV DEBIAN_FRONTEND=noninteractive PYTHONUNBUFFERED=1
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 rtl-433 rtl-sdr tzdata \
 && rm -rf /var/lib/apt/lists/*
COPY receiver.py /opt/receiver.py
CMD ["python3", "-B", "/opt/receiver.py"]
