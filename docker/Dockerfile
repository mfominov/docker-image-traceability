ARG BASE_IMAGE=traceability-app:experiment
FROM ${BASE_IMAGE} AS without-labels

FROM without-labels AS with-labels
ARG SOURCE
ARG REVISION
ARG CREATED
ARG VERSION
ARG DOCUMENTATION
ARG BUILD_URL
ARG UPSTREAM_SOURCE
ARG UPSTREAM_REVISION
LABEL org.opencontainers.image.title="docker-image-traceability" \
      org.opencontainers.image.description="Node.js/Express OCI image traceability experiment" \
      org.opencontainers.image.source="${SOURCE}" \
      org.opencontainers.image.revision="${REVISION}" \
      org.opencontainers.image.created="${CREATED}" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.documentation="${DOCUMENTATION}" \
      org.opencontainers.image.vendor="mfominov" \
      org.opencontainers.image.licenses="Apache-2.0" \
      io.github.docker-image-traceability.build.url="${BUILD_URL}" \
      io.github.docker-image-traceability.upstream.source="${UPSTREAM_SOURCE}" \
      io.github.docker-image-traceability.upstream.revision="${UPSTREAM_REVISION}"
