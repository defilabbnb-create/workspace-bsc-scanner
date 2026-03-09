FROM node:22-bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
  && apt-get install -y --no-install-recommends \
     bash \
     ca-certificates \
     curl \
     git \
     python3 \
     python3-pip \
     tini \
  && apt-get clean \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/openclaw
COPY vendor/openclaw /opt/openclaw
RUN ln -sf /opt/openclaw/openclaw.mjs /usr/local/bin/openclaw

WORKDIR /workspace
COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/usr/bin/tini", "--", "/entrypoint.sh"]
