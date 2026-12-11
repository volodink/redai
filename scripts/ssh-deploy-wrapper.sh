#!/usr/bin/env bash
set -euo pipefail
# No interactive shell or arbitrary SSH command for the automation key.
command=${SSH_ORIGINAL_COMMAND:-}
[[ $command =~ ^deploy\ ([0-9a-f]{40})$ ]] || { echo "Only deploy <main commit SHA> is allowed"; exit 1; }
exec sudo -n /usr/local/sbin/redai-deploy "${BASH_REMATCH[1]}"
