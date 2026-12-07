#!/usr/bin/env bash
# This machine's dev key (arch §11.1, v0.62): the key the dev box's tools send to read what the app
# recorded on the piano server (attempts with their key presses, the client log, the microphone's
# recordings). Without it, or the parent's PIN in the app, the server refuses those.
#
#   tools/dev_key.sh            make a key for this machine and save it; a key it had before is
#                               revoked first, so running it again replaces the key
#   tools/dev_key.sh --list     the dev keys the server has, and when each was last used
#   tools/dev_key.sh --revoke   revoke this machine's key and remove the saved copy
#
# The key is made on the server itself (`python -m app.admin dev-key NAME` in the API container),
# over the same ssh the deploy uses, so only a machine that can already log in to the server can
# have one. The server keeps only its hash. It is saved in ~/.config/piano-master/dev-key, readable
# by you alone, never in the repo. tools/server_config.py reads it from there (or $PIANO_DEV_KEY).
# PIANO_API_CONTAINER names the API's container when it isn't found by name (*piano-api*).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
. "$ROOT/tools/server_env.sh"
# over ssh sudo must not ask for a password (the deploy account); on the server itself it may
if [ "$PIANO_HOST" = local ]; then SUDO=sudo; on_host() { bash -c "$1"; }; else SUDO="sudo -n"; on_host() { ssh "$PIANO_HOST" "$1"; }; fi

NAME="dev box $(hostname -s)"
FILE="$(dirname "$PIANO_CONFIG")/dev-key"

# One connection a run (a server may limit how often ssh connects): find the API's container and
# run each admin command given, one per line, in it.
admin() {
  local cmds="" c
  for c in "$@"; do cmds+="\$SUDO docker exec \"\$c\" python -m app.admin $c"$'\n'; done
  on_host "SUDO='$SUDO'; c=$(printf '%q' "${PIANO_API_CONTAINER:-}")
[ -n \"\$c\" ] || c=\$(\$SUDO docker ps --format '{{.Names}}' | grep -m1 piano-api)
[ -n \"\$c\" ] || { echo 'no running piano-api container found: set PIANO_API_CONTAINER' >&2; exit 3; }
$cmds" || { code=$?; [ $code = 3 ] || echo "couldn't run the command on $PIANO_HOST (ssh or sudo failed, exit $code)" >&2; return $code; }
}
Q=$(printf '%q' "$NAME")

case "${1:-}" in
  --list) admin "dev-keys"; exit 0 ;;
  --revoke) admin "revoke-dev-key $Q" || true; rm -f "$FILE"; echo "revoked; $FILE removed"; exit 0 ;;
  "") ;;
  *) sed -n '2,16p' "$0" >&2; exit 2 ;;
esac

# replace this machine's earlier key, if any, then make the new one (its line starts pmdk_)
OUT="$(admin "revoke-dev-key $Q || true" "dev-key $Q")"
KEY="$(printf '%s\n' "$OUT" | grep -m1 '^pmdk_' | tr -d '\r\n' || true)"
case "$KEY" in pmdk_*) ;; *) echo "the server didn't make a key (is it deployed at v0.62 or later?): $OUT" >&2; exit 1 ;; esac
( umask 077; printf '%s\n' "$KEY" > "$FILE" )
unset KEY OUT
# check it: the server takes it for the client log
code=$(curl -s --cacert "$CADDY_ROOT_CA" -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $(cat "$FILE")" "$PIANO_SERVER/api/logs?limit=1")
[ "$code" = 200 ] || { echo "the key was saved in $FILE, but the server answered $code to it" >&2; exit 1; }
echo "dev key \"$NAME\" saved in $FILE (the server accepts it)"
