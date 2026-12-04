FROM node:22.22.0-bookworm-slim AS app
WORKDIR /app
COPY app/package.json app/package-lock.json ./
RUN npm ci --omit=dev
COPY app/server.js ./
USER node
EXPOSE 8080
CMD ["node", "server.js"]

FROM app AS without-labels

FROM app AS with-labels
ARG SOURCE
ARG REVISION
ARG BUILD_URL
LABEL org.opencontainers.image.title="docker-image-traceability" \
      org.opencontainers.image.source="${SOURCE}" \
      org.opencontainers.image.revision="${REVISION}" \
      org.opencontainers.image.version="git-${REVISION}" \
      org.opencontainers.image.vendor="mfominov" \
      org.opencontainers.image.licenses="Apache-2.0" \
      io.github.docker-image-traceability.build.url="${BUILD_URL}"
