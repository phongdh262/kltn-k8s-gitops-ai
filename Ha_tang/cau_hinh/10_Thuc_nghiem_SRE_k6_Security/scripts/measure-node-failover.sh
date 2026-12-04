#!/usr/bin/env bash
set -euo pipefail

TARGET_NODE="${1:-k3s-worker-02}"
NAMESPACE="${NAMESPACE:-demo-app}"
DEPLOYMENT="${DEPLOYMENT:-web-app}"

T0=$(date +%s)
echo "[FAILOVER] Start monitoring ${TARGET_NODE} at UTC $(date -u '+%Y-%m-%dT%H:%M:%SZ') | ICT $(TZ='Asia/Ho_Chi_Minh' date '+%Y-%m-%d %H:%M:%S')"
echo "[FAILOVER] Stop k3s-agent on ${TARGET_NODE} now: sudo systemctl stop k3s-agent"

NOT_READY_AT=""
while true; do
  NOW=$(date +%s)
  ELAPSED=$(( NOW - T0 ))
  NODE_STATUS=$(kubectl get node "${TARGET_NODE}" -o jsonpath='{range .status.conditions[?(@.type=="Ready")]}{.status}{end}' 2>/dev/null || echo "Unknown")
  READY_PODS=$(kubectl get pods -n "${NAMESPACE}" -l "app=${DEPLOYMENT}" \
    -o jsonpath='{range .items[*]}{.spec.nodeName}:{.status.phase}:{.status.containerStatuses[0].ready} {end}' 2>/dev/null || echo "")
  HEALTHY_OTHER=$(kubectl get pods -n "${NAMESPACE}" -l "app=${DEPLOYMENT}" \
    -o jsonpath='{range .items[*]}{.spec.nodeName}:{.status.containerStatuses[0].ready}{"\n"}{end}' 2>/dev/null \
    | grep -v "^${TARGET_NODE}:" | grep -c ":true" || true)

  if [[ "${NODE_STATUS}" != "True" && -z "${NOT_READY_AT}" ]]; then
    NOT_READY_AT="${ELAPSED}"
    echo "[FAILOVER] Node ${TARGET_NODE} marked NotReady at t=+${NOT_READY_AT}s (UTC $(date -u '+%Y-%m-%dT%H:%M:%SZ'))"
  fi

  echo "  t=+${ELAPSED}s | nodeReady=${NODE_STATUS} | healthyOnSurvivingNodes=${HEALTHY_OTHER}/2 | pods=[${READY_PODS}]"

  if [[ -n "${NOT_READY_AT}" && "${HEALTHY_OTHER}" -ge 2 ]]; then
    echo "[FAILOVER] Converged 2/2 Ready on surviving node at UTC $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
    echo "[FAILOVER] Total MTTR from start: ${ELAPSED}s (Node NotReady at +${NOT_READY_AT}s)"
    break
  fi
  sleep 2
done
