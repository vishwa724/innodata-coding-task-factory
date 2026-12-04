# Runner image: everything the factory needs except the Docker daemon, which is the host's.
# less: click's pager tests call it, and the factory runs click's suite here too.
# Use it through scripts/in_docker.sh, which mounts the host's Docker socket and this
# repository at the same absolute path, so Harbor's bind mounts resolve on the host daemon.
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates curl less \
 && install -m 0755 -d /etc/apt/keyrings \
 && curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc \
 && . /etc/os-release \
 && echo "deb [signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian ${VERSION_CODENAME} stable" \
      > /etc/apt/sources.list.d/docker.list \
 && apt-get update \
 && apt-get install -y --no-install-recommends docker-ce-cli docker-compose-plugin \
 && rm -rf /var/lib/apt/lists/* \
 && git config --system --add safe.directory '*'

RUN pip install --no-cache-dir "harbor==0.25.*"

