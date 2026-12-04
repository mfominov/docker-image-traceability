#!/usr/bin/env bash
set -euo pipefail
variant=${1:?with-labels or without-labels}
case "$variant" in with-labels|without-labels) ;; *) exit 2 ;; esac
: "${GITHUB_REPOSITORY:?}" "${GITHUB_SHA:?}" "${GITHUB_RUN_ID:?}" "${GITHUB_RUN_ATTEMPT:?}"
out="reports/$variant"
mkdir -p "$out"
sha256sum --check reports/base/app.tar.sha256
docker load -i reports/base/app.tar
source_url="https://github.com/$GITHUB_REPOSITORY"
build_url="$source_url/actions/runs/$GITHUB_RUN_ID/attempts/$GITHUB_RUN_ATTEMPT"
version="git-$GITHUB_SHA"
created=$(jq -r .created reports/base/inputs.json)
upstream_source=$(jq -r .upstream reports/base/inputs.json)
upstream_revision=$(jq -r .upstreamRevision reports/base/inputs.json)
image="ghcr.io/${GITHUB_REPOSITORY,,}/$variant"
tag="$image:run-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
args=()
if [[ "$variant" == with-labels ]]; then
  args=(--build-arg "SOURCE=$source_url" --build-arg "REVISION=$GITHUB_SHA"
    --build-arg "CREATED=$created" --build-arg "VERSION=$version"
    --build-arg "DOCUMENTATION=$source_url#readme" --build-arg "BUILD_URL=$build_url"
    --build-arg "UPSTREAM_SOURCE=$upstream_source" --build-arg "UPSTREAM_REVISION=$upstream_revision")
fi
docker build --platform linux/amd64 --provenance=false --sbom=false \
  -f docker/Dockerfile --target "$variant" "${args[@]}" -t "$tag" .
docker push "$tag" | tee "$out/push.txt"
digest=$(sed -nE 's/.*digest: (sha256:[a-f0-9]{64}).*/\1/p' "$out/push.txt" | tail -1)
[[ "$digest" =~ ^sha256:[a-f0-9]{64}$ ]]
reference="$image@$digest"
printf '%s\n' "$reference" > "$out/image-reference.txt"
# Force a registry round trip; scanners must examine what was actually published.
docker image rm "$tag"
docker pull --platform linux/amd64 "$reference"
docker image inspect "$reference" > "$out/inspect.json"
docker buildx imagetools inspect --raw "$reference" > "$out/manifest.json"
config_id=$(docker image inspect "$reference" --format '{{.Id}}')
docker save "$config_id" -o "$out/image.tar"
cp reports/base/inputs.json "$out/build-inputs.json"
cp reports/base/app.tar.sha256 "$out/base-archive-sha256.txt"
cp reports/base/application-sources-sha256.txt "$out/application-sources-sha256.txt"
docker run --rm --platform linux/amd64 --entrypoint /usr/local/bin/node "$reference" \
  -e 'const {createApp}=require("/app/server.js");const s=createApp().listen(0,"127.0.0.1",async()=>{try{const r=await fetch(`http://127.0.0.1:${s.address().port}/health`);const b=await r.json();if(r.status!==200||b.status!=="ok"||b.stack!=="express")throw Error(JSON.stringify(b));console.log(JSON.stringify(b));}catch(e){console.error(e);process.exitCode=1;}finally{s.close();}});' \
  > "$out/smoke.json"
jq -n --arg source "$source_url" --arg revision "$GITHUB_SHA" --arg created "$created" \
  --arg version "$version" --arg docs "$source_url#readme" --arg build "$build_url" \
  --arg upstream "$upstream_source" --arg upstreamRevision "$upstream_revision" \
  '{"org.opencontainers.image.title":"docker-image-traceability",
    "org.opencontainers.image.description":"Node.js/Express OCI image traceability experiment",
    "org.opencontainers.image.source":$source,"org.opencontainers.image.revision":$revision,
    "org.opencontainers.image.created":$created,"org.opencontainers.image.version":$version,
    "org.opencontainers.image.documentation":$docs,"org.opencontainers.image.vendor":"mfominov",
    "org.opencontainers.image.licenses":"Apache-2.0",
    "io.github.docker-image-traceability.build.url":$build,
    "io.github.docker-image-traceability.upstream.source":$upstream,
    "io.github.docker-image-traceability.upstream.revision":$upstreamRevision}' > "$out/expected-labels.json"
# Scan is deliberately after push, pull-by-digest and runtime verification.
bash scripts/scan.sh "$out"
