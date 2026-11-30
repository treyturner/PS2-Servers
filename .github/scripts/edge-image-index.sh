#!/usr/bin/env bash
# Read a remote tag and validate the runnable manifests in the index it points to.
edge_index_digest() {
  local reference=$1 digest index
  digest=$(docker buildx imagetools inspect "$reference" --format '{{ .Manifest.Digest }}') || return
  if [[ ! "$digest" =~ ^sha256:[0-9a-f]{64}$ ]]; then
    echo "Could not resolve the manifest digest for $reference" >&2
    return 1
  fi
  index=$(docker buildx imagetools inspect "${reference%:*}@$digest" --raw) || return
  if ! jq -e '
    (.mediaType == "application/vnd.oci.image.index.v1+json" or
     .mediaType == "application/vnd.docker.distribution.manifest.list.v2+json") and
    ([.manifests[]
      | select(.annotations["vnd.docker.reference.type"] != "attestation-manifest")
      | (.platform.os + "/" + .platform.architecture)] | sort)
    == ["linux/amd64", "linux/arm64"]
  ' <<< "$index" >/dev/null; then
    printf 'Expected amd64 and arm64 in %s; got\n%s\n' "$reference" "$index" >&2
    return 1
  fi
  printf '%s\n' "$digest"
}
