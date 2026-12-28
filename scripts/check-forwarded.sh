#!/bin/sh
# APP-HTTP-007: a forwarded client address counts only from the web container and the tunnel. The
# observable is the refusal limit (guard.py): a client that sends 10 wrong tokens in a minute gets
# 429, and the limit counts per client address. A forged X-Forwarded-For that the API believed would
# give every request its own address and so never reach 429.
#
# Usage: check-forwarded.sh API_CONTAINER WORKER_CONTAINER [TUNNEL_CONTAINER]
# The stack must be up. The tunnel container has the address of cloudflared and has Python.
set -eu

API="${1:?container of the api service}"
WORKER="${2:?container of the worker service}"
TUNNEL="${3:-}"

# argv: URL, the number of requests, and the header. {} in it becomes a new address each time.
PROBE='
import sys, urllib.request, urllib.error
url, count, forwarded = sys.argv[1], int(sys.argv[2]), sys.argv[3]
codes = []
for number in range(count):
    headers = {"Authorization": "Bearer wrong", "X-Forwarded-For": forwarded.replace("{}", f"198.51.100.{number + 1}")}
    try:
        urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=10)
        codes.append(200)
    except urllib.error.HTTPError as error:
        codes.append(error.code)
print(*codes)
'

IMAGE="$(docker inspect -f '{{.Config.Image}}' "$API")"
NETWORK="$(docker inspect -f '{{range $name, $_ := .NetworkSettings.Networks}}{{$name}}{{"\n"}}{{end}}' "$API" | grep '_proxy$')"
JOBS_PATH=/api/v1/admin/jobs
LIMITED="401 401 401 401 401 401 401 401 401 401 429"

check() {
	if [ "$3" != "$2" ]; then
		echo "FAIL $1: expected '$2', got '$3'" >&2
		exit 1
	fi
	echo "ok   $1: $3"
}
on_proxy_network() {
	docker run --rm --network "$NETWORK" --entrypoint python "$IMAGE" -c "$PROBE" "$@"
}
# While it lives, the containers above get another address, so no two probes share a count.
neighbour="$(docker run -d --rm --network "$NETWORK" --entrypoint python "$IMAGE" -c 'import time; time.sleep(600)')"
trap 'docker rm -f "$neighbour" >/dev/null 2>&1 || true' EXIT

echo "==> forged X-Forwarded-For from hosts that are not a proxy (APP-HTTP-007)"
check "the worker" "$LIMITED" "$(docker exec "$WORKER" python -c "$PROBE" "http://api:8000$JOBS_PATH" 11 '{}')"
# Throwaway containers, so the counts that the probes use up are not the one of the host, which the
# browser tests share.
check "a neighbour of the web container" "$LIMITED" "$(docker exec "$neighbour" python -c "$PROBE" "http://api:8000$JOBS_PATH" 11 '{}')"

if [ -z "$TUNNEL" ]; then
	echo "==> forged X-Forwarded-For through the web app"
	# nginx appends the address that connected to it, and the API reads that one.
	check "a browser" "$LIMITED" "$(on_proxy_network "http://web:8080$JOBS_PATH" 11 '{}')"
else
	echo "==> the visitor behind the tunnel"
	through() {
		docker exec "$TUNNEL" python -c "$PROBE" "http://web:8080$JOBS_PATH" "$@"
	}
	check "a visitor" "$LIMITED" "$(through 11 203.0.113.7)"
	check "another visitor has an own count" 401 "$(through 1 203.0.113.8)"
	check "a forged entry before the real one has no effect" 429 "$(through 1 '{}, 203.0.113.7')"
fi
echo "check-forwarded passed"
