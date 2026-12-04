#!/usr/bin/env bash
set -euo pipefail

MODE="${1:-}"
NAMESPACE="${NAMESPACE:-demo-app}"
DEPLOYMENT="${DEPLOYMENT:-web-app}"

usage() {
  echo "Usage: $0 <drift|crash>"
  echo "  drift : Scale ${NAMESPACE}/${DEPLOYMENT} to 1 and measure Argo CD selfHeal convergence"
  echo "  crash : Terminate PID 1 inside one ${NAMESPACE}/${DEPLOYMENT} pod and print exact MTTD reference timestamp"
  exit 1
}

[[ -z "${MODE}" ]] && usage

if [[ "${MODE}" == "drift" ]]; then
  EXPECTED=$(kubectl get deployment "${DEPLOYMENT}" -n "${NAMESPACE}" -o jsonpath='{.spec.replicas}')
  TARGET_DRIFT=1
  if [[ "${EXPECTED}" == "1" ]]; then
    TARGET_DRIFT=3
  fi

  T0=$(date +%s)
  echo "[DRIFT] Timestamp UTC: $(date -u '+%Y-%m-%dT%H:%M:%SZ') | ICT: $(TZ='Asia/Ho_Chi_Minh' date '+%Y-%m-%d %H:%M:%S')"
  echo "[DRIFT] Command: kubectl scale deployment/${DEPLOYMENT} -n ${NAMESPACE} --replicas=${TARGET_DRIFT} (expected Git state: ${EXPECTED})"
  kubectl scale deployment/"${DEPLOYMENT}" -n "${NAMESPACE}" --replicas="${TARGET_DRIFT}"

  while true; do
    CURR_SPEC=$(kubectl get deployment "${DEPLOYMENT}" -n "${NAMESPACE}" -o jsonpath='{.spec.replicas}')
    CURR_READY=$(kubectl get deployment "${DEPLOYMENT}" -n "${NAMESPACE}" -o jsonpath='{.status.readyReplicas}')
    CURR_READY="${CURR_READY:-0}"
    ELAPSED=$(( $(date +%s) - T0 ))
    echo "  t=+${ELAPSED}s | spec.replicas=${CURR_SPEC} | readyReplicas=${CURR_READY}"
    if [[ "${CURR_SPEC}" == "${EXPECTED}" && "${CURR_READY}" == "${EXPECTED}" && "${ELAPSED}" -gt 2 ]]; then
      echo "[DRIFT] Self-healed at $(date -u '+%Y-%m-%dT%H:%M:%SZ') | Elapsed: ${ELAPSED}s"
      break
    fi
    sleep 2
  done

elif [[ "${MODE}" == "crash" ]]; then
  POD=$(kubectl get pods -n "${NAMESPACE}" -l "app=${DEPLOYMENT}" -o jsonpath='{.items[0].metadata.name}')
  NODE=$(kubectl get pod "${POD}" -n "${NAMESPACE}" -o jsonpath='{.spec.nodeName}')
  BEFORE_RESTARTS=$(kubectl get pod "${POD}" -n "${NAMESPACE}" -o jsonpath='{.status.containerStatuses[0].restartCount}')

  T0=$(date +%s)
  echo "[CRASH] Target Pod: ${POD} (Node: ${NODE}, Restarts before: ${BEFORE_RESTARTS})"
  echo "[CRASH] Inject Timestamp UTC: $(date -u '+%Y-%m-%dT%H:%M:%SZ') | ICT: $(TZ='Asia/Ho_Chi_Minh' date '+%Y-%m-%d %H:%M:%S')"
  echo "[CRASH] Command: kubectl exec -n ${NAMESPACE} ${POD} -- python -c 'import os, signal; os.kill(1, signal.SIGTERM)'"
  kubectl exec -n "${NAMESPACE}" "${POD}" -- python -c "import os, signal; os.kill(1, signal.SIGTERM)" || true

  while true; do
    AFTER_RESTARTS=$(kubectl get pod "${POD}" -n "${NAMESPACE}" -o jsonpath='{.status.containerStatuses[0].restartCount}')
    READY=$(kubectl get pod "${POD}" -n "${NAMESPACE}" -o jsonpath='{.status.containerStatuses[0].ready}')
    ELAPSED=$(( $(date +%s) - T0 ))
    echo "  t=+${ELAPSED}s | restarts=${AFTER_RESTARTS} | ready=${READY}"
    if [[ "${AFTER_RESTARTS}" -gt "${BEFORE_RESTARTS}" && "${READY}" == "true" ]]; then
      echo "[CRASH] Pod recovered at $(date -u '+%Y-%m-%dT%H:%M:%SZ') | Pod recovery time: ${ELAPSED}s"
      echo "[CRASH] Compare Inject Timestamp above with first Telegram alert timestamp for MTTD."
      break
    fi
    sleep 1
  done
else
  usage
fi
