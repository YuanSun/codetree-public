#!/usr/bin/env bash
# Shared settings, sourced by the other scripts. Override any of these in your environment.
export KAFKA_BOOTSTRAP="${KAFKA_BOOTSTRAP:-confluent-kafka-cp-kafka.kafka.svc.cluster.local:9092}"
export MINIKUBE_PROFILE="${MINIKUBE_PROFILE:-keda-lab}"

# render <file>: print a manifest with only ${KAFKA_BOOTSTRAP} substituted.
# Uses sed rather than envsubst so it also works on stock macOS.
render() {
  local value
  value=$(printf '%s' "$KAFKA_BOOTSTRAP" | sed -e 's/[\\&|]/\\&/g')
  sed -e "s|\${KAFKA_BOOTSTRAP}|${value}|g" "$1"
}
