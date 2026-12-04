# Based on ex-devops-team/distroless apps/nodejs/Dockerfile.distroless-dynamic.
# Modified: base references are supplied by digest; context is the bundled app/ directory.
ARG BUILDER_IMAGE=node:22.22.0-bookworm
ARG RUNTIME_IMAGE=node:22.22.0-bookworm-slim
FROM ${BUILDER_IMAGE} AS quality
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY server.js server.test.js eslint.config.js ./
RUN npm run lint && npm test

FROM quality AS production
RUN npm prune --omit=dev

FROM ${RUNTIME_IMAGE}
WORKDIR /app
COPY --from=production /app/package.json /app/package-lock.json /app/server.js ./
COPY --from=production /app/node_modules ./node_modules
USER node
EXPOSE 8080
CMD ["node", "server.js"]
