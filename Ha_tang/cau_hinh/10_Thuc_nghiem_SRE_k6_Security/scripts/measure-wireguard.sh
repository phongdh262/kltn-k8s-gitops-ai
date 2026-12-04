#!/usr/bin/env bash
set -euo pipefail

PEERS=("10.10.0.2" "10.10.0.3")
PING_COUNT="${PING_COUNT:-20}"
IPERF_SECONDS="${IPERF_SECONDS:-15}"

echo "=== WireGuard Mesh Measurement ($(date -u '+%Y-%m-%dT%H:%M:%SZ')) ==="
echo "Host: $(hostname) | Local wg0:"
ip -brief addr show wg0 || true

for peer in "${PEERS[@]}"; do
  echo ""
  echo "--- [PING] $(hostname) -> ${peer} (${PING_COUNT} packets) ---"
  ping -c "${PING_COUNT}" -i 0.2 "${peer}"
done

if command -v iperf3 >/dev/null 2>&1; then
  for peer in "${PEERS[@]}"; do
    echo ""
    echo "--- [IPERF3] $(hostname) -> ${peer} (${IPERF_SECONDS}s) ---"
    iperf3 -c "${peer}" -t "${IPERF_SECONDS}" || echo "[WARN] Start 'iperf3 -s' on ${peer} first."
  done
else
  echo ""
  echo "[INFO] iperf3 not installed. Install with: sudo apt-get update && sudo apt-get install -y iperf3"
fi
