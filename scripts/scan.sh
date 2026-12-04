#!/usr/bin/env bash
set -euo pipefail
mkdir -p reports

docker run --rm -v "$PWD:/work:ro" anchore/syft:v1.57.2 \
  scan docker-archive:/work/image.tar -o syft-json > reports/syft.sbom.json
echo "::group::Syft SBOM — image labels"
cat reports/syft.sbom.json | jq '.source.metadata.labels // {}'
echo "::endgroup::"

docker run --rm -v "$PWD:/work:ro" anchore/grype:v0.122.1 \
  docker-archive:/work/image.tar -o json > reports/grype.json
echo "::group::Grype report — image labels"
cat reports/grype.json | jq '.source.target.labels // {}'
echo "::endgroup::"

docker run --rm -v "$PWD:/work:ro" aquasec/trivy:0.77.0 image \
  --input /work/image.tar --format cyclonedx > reports/trivy.sbom.json
echo "::group::Trivy SBOM — image labels"
cat reports/trivy.sbom.json | jq '[.metadata.component.properties[]? |
  select(.name | startswith("aquasecurity:trivy:Labels:"))]'
echo "::endgroup::"
