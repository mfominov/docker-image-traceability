#!/usr/bin/env bash
set -euo pipefail
out=$(cd "${1:?report directory}" && pwd)
cache="${RUNNER_TEMP:-/tmp}/traceability-scanner-cache"
mkdir -p "$cache/grype" "$cache/trivy"
# Fixed versions; record resolved container identities as part of the evidence.
for scanner in anchore/syft:v1.57.2 anchore/grype:v0.122.1 aquasec/trivy:0.77.0; do
  docker pull "$scanner"
done
syft_id=$(docker image inspect anchore/syft:v1.57.2 --format '{{.Id}}')
grype_id=$(docker image inspect anchore/grype:v0.122.1 --format '{{.Id}}')
trivy_id=$(docker image inspect aquasec/trivy:0.77.0 --format '{{.Id}}')
docker image inspect anchore/syft:v1.57.2 anchore/grype:v0.122.1 aquasec/trivy:0.77.0 > "$out/scanner-images.json"
docker run --rm "$syft_id" version > "$out/syft-version.txt"
docker run --rm "$grype_id" version > "$out/grype-version.txt"
docker run --rm "$trivy_id" --version > "$out/trivy-version.txt"
docker run --rm -v "$out:/work" "$syft_id" scan docker-archive:/work/image.tar \
  -o syft-json=/work/syft.json -o cyclonedx-json=/work/syft.cdx.json -o spdx-json=/work/syft.spdx.json
docker run --rm -v "$out:/work:ro" -v "$cache/grype:/cache" -e GRYPE_DB_CACHE_DIR=/cache "$grype_id" \
  docker-archive:/work/image.tar -o json > "$out/grype-image.json"
docker run --rm -v "$out:/work:ro" -v "$cache/grype:/cache" -e GRYPE_DB_CACHE_DIR=/cache "$grype_id" \
  sbom:/work/syft.json -o json > "$out/grype-sbom.json"
docker run --rm -v "$out:/work:ro" -v "$cache/grype:/cache" -e GRYPE_DB_CACHE_DIR=/cache "$grype_id" \
  db status -o json > "$out/grype-db.json"
docker run --rm -v "$out:/work:ro" -v "$cache/trivy:/cache" -e TRIVY_CACHE_DIR=/cache "$trivy_id" image \
  --input /work/image.tar --scanners vuln --list-all-pkgs --format json > "$out/trivy.json"
docker run --rm -v "$out:/work:ro" -v "$cache/trivy:/cache" -e TRIVY_CACHE_DIR=/cache "$trivy_id" image \
  --input /work/image.tar --format cyclonedx > "$out/trivy.cdx.json"
docker run --rm -v "$out:/work:ro" -v "$cache/trivy:/cache" -e TRIVY_CACHE_DIR=/cache "$trivy_id" image \
  --input /work/image.tar --format spdx-json > "$out/trivy.spdx.json"
docker run --rm -v "$cache/trivy:/cache" -e TRIVY_CACHE_DIR=/cache "$trivy_id" --version > "$out/trivy-db-version.txt"
# Raw scanner files above are never augmented with labels by this project.
python3 scripts/report.py variant "$out"
