#!/usr/bin/env bash
# Usage: ./scripts/render.sh keda/scaled-object.yaml | kubectl apply -f -
set -euo pipefail
source "$(dirname "$0")/env.sh"
render "$1"
