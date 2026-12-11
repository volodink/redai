#!/usr/bin/env bash
set -euo pipefail
umask 077
[[ $EUID -eq 0 ]] || exit 1
[[ $# -eq 1 ]] || exit 1
[[ $1 == rollback || $1 =~ ^[0-9a-f]{40}$ ]] || exit 1
root=/opt/redai
envfile=/etc/redai/demo.env
[[ -f $envfile ]] || { echo "Bootstrap first"; exit 1; }
exec 9>/run/lock/redai-demo.lock
flock -n 9 || { echo "Deployment already running"; exit 1; }
if [[ ! -d $root/source.git ]]; then
    git clone --bare https://github.com/volodink/redai.git "$root/source.git"
fi
git --git-dir="$root/source.git" fetch --no-tags https://github.com/volodink/redai.git +refs/heads/main:refs/heads/main
current=$(readlink "$root/current" || true)
previous=$(readlink "$root/previous" || true)
sha=$1
if [[ $sha == rollback ]]; then
    [[ $previous =~ ^releases/[0-9a-f]{40}$ ]] || { echo "No previous release"; exit 1; }
    sha=${previous#releases/}
else
    # Reject stale, unmerged, or PR commits even if the SSH key is stolen.
    [[ $sha == "$(git --git-dir="$root/source.git" rev-parse refs/heads/main)" ]] || { echo "Not current main; refusing"; exit 1; }
fi
release="$root/releases/$sha"
if [[ ! -d $release ]]; then
    staging=$(mktemp -d "$root/releases/.staging.XXXXXXXX")
    git --git-dir="$root/source.git" archive "$sha" | tar -xf - -C "$staging"
    mv "$staging" "$release"
fi
compose() {
    local dir=$1
    shift
    docker compose --project-name redai-demo --env-file "$envfile" -f "$dir/compose.demo.yaml" "$@"
}
activate() {
    compose "$1" config --quiet &&
    compose "$1" build &&
    compose "$1" up -d --wait --wait-timeout 240 &&
    compose "$1" exec -T caddy caddy validate --config /etc/caddy/Caddyfile
}
# The public certificate may take additional time to issue; require a trusted
# TLS connection and 401 before declaring the demo publicly ready.
site=$(sed -n 's/^DEMO_SITE=//p' "$envfile")
probe() {
    local status
    status=$(curl --silent --show-error --retry 12 --retry-all-errors --retry-delay 5 --connect-timeout 5 --max-time 10 --retry-max-time 120 --resolve "$site:443:127.0.0.1" -o /dev/null -w '%{http_code}' "https://$site/") || return 1
    [[ $status == 401 ]]
}
if activate "$release" && probe; then
    if [[ -n $current && $current != "releases/$sha" ]]; then ln -sfn "$current" "$root/previous"; fi
    ln -sfn "releases/$sha" "$root/current"
    echo "Demo activated: $sha (trusted TLS and anonymous denial verified)"
else
    echo "Activation failed; restoring previous application version if available"
    if [[ $current =~ ^releases/[0-9a-f]{40}$ && $current != "releases/$sha" ]]; then
        activate "$root/$current" && probe || echo "Rollback failed; operator inspection required"
    else
        compose "$release" stop caddy || true
    fi
    exit 1
fi
