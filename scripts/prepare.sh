#!/usr/bin/env bash
set -euo pipefail
mkdir -p reports/base
# The application is bundled in this repository. This revision is attribution only.
upstream_revision=e6545cc306f4dc3ed03c69ec366a91931c8737b2
sha256sum app/server.js app/package.json app/package-lock.json app/server.test.js \
  app/eslint.config.js app/.dockerignore > reports/base/application-sources-sha256.txt
for spec in 'node:22.22.0-bookworm' 'gcr.io/distroless/nodejs22-debian12:nonroot'; do
  docker pull --platform linux/amd64 "$spec"
done
builder=$(docker image inspect node:22.22.0-bookworm --format '{{index .RepoDigests 0}}')
runtime=$(docker image inspect gcr.io/distroless/nodejs22-debian12:nonroot --format '{{index .RepoDigests 0}}')
docker build --platform linux/amd64 --provenance=false --sbom=false \
  --build-arg "BUILDER_IMAGE=$builder" --build-arg "RUNTIME_IMAGE=$runtime" \
  -f docker/Dockerfile.app -t traceability-app:experiment app
docker image inspect traceability-app:experiment > reports/base/inspect.json
docker save traceability-app:experiment -o reports/base/app.tar
sha256sum reports/base/app.tar > reports/base/app.tar.sha256
jq -n --arg revision "$upstream_revision" --arg builder "$builder" --arg runtime "$runtime" \
  --arg created "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  '{applicationPath:"app",upstream:"https://github.com/ex-devops-team/distroless",upstreamRevision:$revision,builder:$builder,runtime:$runtime,created:$created}' \
  > reports/base/inputs.json
cp LICENSE reports/base/application-LICENSE
cp NOTICE reports/base/application-NOTICE
