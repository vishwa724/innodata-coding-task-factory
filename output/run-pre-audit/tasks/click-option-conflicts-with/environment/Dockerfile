FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64

RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# The repository at the task's base commit. All existing tests pass here.
RUN git clone --quiet https://github.com/pallets/click.git /app \
 && cd /app \
 && git checkout --quiet cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
 && git config --global --add safe.directory /app
WORKDIR /app
RUN pip install --no-cache-dir -e . pytest==9.2.0
