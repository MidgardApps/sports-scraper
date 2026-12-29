#!/bin/sh
# Count the refused sign-ins and the blocked requests of the last hour, and tell a monitoring service.
# The service writes to you when there are many, and also when this script no longer runs
# (INFRA-OBS-003, INFRA-OBS-006). The message is a number: no address and no name leaves the machine.
#   sh scripts/watch-refusals.sh            settings: .env.watch, see .env.watch.example
set -eu

cd "$(CDPATH='' cd -- "$(dirname "$0")/.." && pwd)"
SETTINGS="${WATCH_SETTINGS:-.env.watch}"
COMPOSE="${COMPOSE:-docker compose -f docker-compose.prod.yml}"
test -f "$SETTINGS" || {
	echo "no $SETTINGS: copy .env.watch.example" >&2
	exit 1
}
ping_url="$(sed -n 's/^WATCH_PING_URL=//p' "$SETTINGS" | tail -n 1)"
most="$(sed -n 's/^WATCH_MOST_PER_HOUR=//p' "$SETTINGS" | tail -n 1)"
test -n "$ping_url" || {
	echo "WATCH_PING_URL is missing in $SETTINGS" >&2
	exit 1
}

umask 077
lines="$(mktemp)"
trap 'rm -f "$lines"' EXIT
# A file and not a pipe, so that a log that cannot be read is a failure and not a quiet hour.
# The login server writes its own lines about a wrong password or code. They hold a name, so they stay
# in this file, which only its owner can read, and which ends with the script.
$COMPOSE logs --no-log-prefix --since 1h api authelia >"$lines"
count="$(grep -cE '"event": "(login_failed|token_refused|requests_blocked)"|Unsuccessful .* authentication attempt' "$lines" || true)"
if [ "$count" -gt "${most:-30}" ]; then
	ping_url="$ping_url/fail"
fi

# The address is a secret, so curl reads it from its input and not from its arguments.
curl --config - <<CURL
url = "$ping_url"
data-raw = "$count refused sign-ins and blocked requests in the last hour"
output = "/dev/null"
fail
silent
show-error
retry = 5
max-time = 30
CURL
echo "$count refusals in the last hour"
