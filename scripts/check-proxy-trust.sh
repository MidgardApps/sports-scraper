#!/bin/sh
# Run docker-compose.prod.yml with the images of this checkout, and check that people sign in at the
# login server of the file (RACE-037), that the API trusts a forwarded client address only from the web
# proxy and the tunnel (APP-HTTP-007), that every image of the file has a digest (DOCKER-COMPOSE-001),
# and that only the web port is published (DOCKER-COMPOSE-006). Nothing here reaches Cloudflare.
# The proxy-trust job of the ops workflow and scripts/check-ci-local.sh both run it.
set -eu

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

export COMPOSE_DISABLE_ENV_FILE=1 COMPOSE_PROJECT_NAME=sports-gate-vm
export POSTGRES_USER=sports POSTGRES_PASSWORD=sports-gate-only POSTGRES_DB=sports
export SCHEDULE_ENABLED=false LLM_DEFAULT_API_KEY='' COMPOSE_PROFILES=internet SMTP_ADDRESS=''
export AUTH_HOST=auth.example.org PUBLIC_URL=https://races.example.org
# Its own port and subnet, so it runs beside a local stack.
export WEB_PORT=15174 PROXY_SUBNET=10.213.77.64/28 WEB_ADDRESS=10.213.77.74 CATALOG_NETWORK=sports-gate-vm-catalog
export TUNNEL_SUBNET=10.213.77.96/28 TUNNEL_ADDRESS=10.213.77.106
# The images are built here and have no registry digest, so a second file puts their local tags in
# place of the digests. The first check below reads the real file.
no_digest=sha256:0000000000000000000000000000000000000000000000000000000000000000
export SPORTS_VERSION=gate SPORTS_API_DIGEST="$no_digest" SPORTS_WEB_DIGEST="$no_digest"

pinned_images="$(docker compose -f docker-compose.prod.yml config --images)"
echo "$pinned_images"
if echo "$pinned_images" | grep -v '@sha256:[0-9a-f]\{64\}$'; then
	echo "an image of docker-compose.prod.yml has no digest" >&2
	exit 1
fi

mkdir -p .cache
work="$(mktemp -d)"
export AUTH_DIR="$work/auth" TUNNEL_TOKEN_FILE="$work/token"
AUTH_UID="$(id -u)" AUTH_GID="$(id -g)"
export AUTH_UID AUTH_GID
echo not-a-token >"$TUNNEL_TOKEN_FILE"
cat >.cache/prod-local-images.yml <<'YML'
services:
  migrate:
    image: ghcr.io/midgardapps/sports-scraper-api:gate
  people:
    image: ghcr.io/midgardapps/sports-scraper-api:gate
  api:
    image: ghcr.io/midgardapps/sports-scraper-api:gate
  worker:
    image: ghcr.io/midgardapps/sports-scraper-api:gate
  web:
    image: ghcr.io/midgardapps/sports-scraper-web:gate
  # Its address is the one of the tunnel, and its requests are those of visitors.
  cloudflared:
    image: ghcr.io/midgardapps/sports-scraper-api:gate
    command: !override ["python", "-c", "import time; time.sleep(3600)"]
    # Where check-factor.py keeps a browser between two steps.
    tmpfs: [/tmp]
    healthcheck: !override
      test: ["CMD", "python", "-c", "pass"]
      interval: 5s
YML

stack() {
	docker compose -f docker-compose.prod.yml -f .cache/prod-local-images.yml "$@"
}
stub=""
trap 'test -z "$stub" || kill "$stub" 2>/dev/null || true; stack down -v --remove-orphans >/dev/null 2>&1 || true; rm -rf "$work"' EXIT

docker build -q -t ghcr.io/midgardapps/sports-scraper-api:gate api
docker build -q -t ghcr.io/midgardapps/sports-scraper-web:gate web
docker compose -f docker-compose.prod.yml pull --quiet postgres authelia

echo "==> the login server, set up by the scripts of the README"
OIDC_CLIENT_SECRET="$(sh scripts/login-setup.sh | sed -n 's/^OIDC_CLIENT_SECRET=//p')"
export OIDC_CLIENT_SECRET
sh scripts/login-user.sh add reader reader@example.org reader
sh scripts/login-user.sh add operator operator@example.org operator
sh scripts/login-user.sh add admin admin@example.org reader
sh scripts/login-user.sh role admin admin
sh scripts/login-user.sh add stranger stranger@example.org reader
sh scripts/login-user.sh add gone gone@example.org reader
sh scripts/login-user.sh remove gone
[ "$(sh scripts/login-user.sh list | wc -l)" -eq 4 ]
if sh scripts/login-user.sh role nobody admin || sh scripts/login-user.sh role admin owner; then
	echo "login-user.sh changed the role of nobody, or to a role that does not exist" >&2
	exit 1
fi
[ "$(sh scripts/login-user.sh list | sed -n 's/^admin\t//p')" = "$(printf 'sports-admins\tadmin@example.org')" ]
# The test knows the passwords, which the scripts never show.
password="$(openssl rand -hex 16)"
digest="$(docker run --rm --network none "$(stack config --images | grep authelia/ | sort -u)" \
	authelia crypto hash generate argon2 --variant argon2id --memory 19456 --iterations 2 --parallelism 1 \
	--password "$password" | sed -n 's/^Digest: //p')"
users="$(jq --arg digest "$digest" '.users[].password = $digest | .users.stranger.groups = []' "$AUTH_DIR/users.json")"
printf '%s\n' "$users" >"$AUTH_DIR/users.json"

stack up --wait --pull never
curl -fsS "http://127.0.0.1:$WEB_PORT/api/v1/health"
echo
sh scripts/check-forwarded.sh "$(stack ps -q api)" "$(stack ps -q worker)" "$(stack ps -q cloudflared)"

echo "==> sign in"
# visit SCRIPT WORDS: run a check in the place of the tunnel, with the browser of login_browser.py.
visit() {
	check="$1"
	shift
	sed '/^from login_browser import/d' "$check" | cat scripts/login_browser.py - |
		stack exec -T cloudflared python - races.example.org auth.example.org "$password" "$@"
}
visit scripts/check-login.py

# check-login.py writes both addresses into each request, and only the last one is true.
stack logs --no-log-prefix authelia >"$work/login.log" 2>&1
grep -q 'remote_ip=203\.0\.113\.50' "$work/login.log"
if grep 'remote_ip=198\.51\.100\.' "$work/login.log"; then
	echo "the login server believed an address that a visitor invented" >&2
	exit 1
fi

echo "==> the mail for a new password"
# Without a mail server the login writes its last mail to this file.
mail="$AUTH_DIR/mail.txt"
for part in 'Calendário de corridas' races.example.org 'https://auth.example.org/reset-password/' 203.0.113.50; do
	grep -qF "$part" "$mail" || {
		echo "the mail does not name $part" >&2
		exit 1
	}
done
if grep -i 'authelia\|198\.51\.100' "$mail"; then
	echo "the mail is not the one of deploy/login-mail" >&2
	exit 1
fi

# A mail program makes a link of a bare address and paints it blue, also on the green head.
if grep -n 'trimPrefix' deploy/login-mail/*.html | grep -v '<a [^>]*href="{{ env "PUBLIC_URL" }}"'; then
	echo "a mail names the address of the app without a link" >&2
	exit 1
fi

echo "==> an admin invites and removes a person"
# An admin signs in with a second factor, so the session comes from the API itself.
session="$(
	stack exec -T api python - <<'PY'
from datetime import UTC, datetime

from sports_api.access import Identity, open_login
from sports_api.config import load_settings
from sports_api.db import make_engine, make_session_factory

with make_session_factory(make_engine(load_settings()))() as session:
    print(open_login(session, Identity("Ana", "admin", "gate", "admin"), datetime.now(UTC)))
PY
)"
# Without a mail server the last mail is in a file of the service that sends it.
last_token() {
	stack exec -T people python -c "print(open('/tmp/mail.txt', encoding='utf-8').read())" |
		sed -n 's|^https://races\.example\.org/[a-z-]*#||p'
}
visit scripts/check-people.py "$session" invite
visit scripts/check-people.py "$session" walk "$(last_token)"
[ "$(sh scripts/login-user.sh list | sed -n 's/^eva\t//p')" = "$(printf 'sports-readers\teva@example.org')" ]
visit scripts/check-people.py "$session" leave "$(last_token)"
if sh scripts/login-user.sh list | grep '^eva'; then
	echo "the list of the host is not the one of the service" >&2
	exit 1
fi
# The service sees the list, and none of the keys of the login server. Only the API reaches it.
[ "$(stack exec -T people python -c "import os; print(os.listdir('/auth'))")" = "['users.json']" ]
for other in worker cloudflared; do
	if stack exec -T "$other" python -c "import socket; socket.getaddrinfo('people', 8001)" 2>/dev/null; then
		echo "$other reaches the service that changes the people" >&2
		exit 1
	fi
done
if stack logs people api | grep -i 'eva@\|argon2\|convite#\|palavra-passe#'; then
	echo "a log names a person or a link" >&2
	exit 1
fi

echo "==> a person manages the second factor, and an admin removes the one of somebody else"
# The code of the last mail of the login server.
mail_code() {
	tr -d '\r' <"$mail" | grep -xE '[A-Z0-9]{8}' | tail -1
}
for name in admin reader; do
	visit scripts/check-factor.py start "$name"
	visit scripts/check-factor.py set-up "$name" "$(mail_code)"
done
visit scripts/check-factor.py reset admin reader
visit scripts/check-factor.py gone reader
stack exec -T people python -c "print(open('/tmp/mail.txt', encoding='utf-8').read())" |
	grep -qF 'https://auth.example.org/seguranca'
if [ "$(stack exec -T people python -c "import os; print(os.listdir('/resets'))")" != '[]' ]; then
	echo "a question or an answer about a second factor stays" >&2
	exit 1
fi
# The helper reaches no network, and says no name.
[ "$(docker inspect -f '{{.HostConfig.NetworkMode}}' "$(stack ps -q factor-reset)")" = none ]
stack logs --no-log-prefix factor-reset | sort -u | tee "$work/resets"
if grep -qv '^second factor reset: done$' "$work/resets"; then
	echo "the helper said something else" >&2
	exit 1
fi

echo "==> a person who lost the phone, without the page"
# The admin still has the one of check-factor.py.
COMPOSE="docker compose -f docker-compose.prod.yml -f .cache/prod-local-images.yml" \
	sh scripts/login-user.sh reset-factor admin
if stack exec -T authelia authelia storage user totp delete admin --config /config/configuration.yml 2>/dev/null; then
	echo "the second factor is still there" >&2
	exit 1
fi

echo "==> the list of people, as the login server writes it after a change of a password"
mkdir "$work/yaml"
cat >"$work/yaml/users.json" <<'YML'
users:
    reader:
        password: $argon2id$v=19$m=19456,t=2,p=1$c2FsdA$aGFzaA
        displayname: 'Rui: "R" Costa'
        email: reader@example.org
        groups:
            - sports-readers
        extra: {}
YML
AUTH_DIR="$work/yaml" sh scripts/login-user.sh add new new@example.org operator
AUTH_DIR="$work/yaml" sh scripts/login-user.sh remove new
AUTH_DIR="$work/yaml" sh scripts/login-user.sh role reader operator
[ "$(AUTH_DIR="$work/yaml" sh scripts/login-user.sh list)" = "$(printf 'reader\tsports-operators\treader@example.org')" ]
jq -e '.users.reader.password == "$argon2id$v=19$m=19456,t=2,p=1$c2FsdA$aGFzaA"' "$work/yaml/users.json"

echo "==> the refusals of the last hour reach the monitoring service"
python3 scripts/ping-stub.py 18032 >"$work/pings" &
stub=$!
printf 'WATCH_PING_URL=http://127.0.0.1:18032/check\nWATCH_MOST_PER_HOUR=1000\n' >"$work/watch"
export COMPOSE="docker compose -f docker-compose.prod.yml -f .cache/prod-local-images.yml"
sleep 1
WATCH_SETTINGS="$work/watch" sh scripts/watch-refusals.sh
sed -i 's/=1000$/=5/' "$work/watch"
WATCH_SETTINGS="$work/watch" sh scripts/watch-refusals.sh
kill "$stub"
cat "$work/pings"
# The wrong passwords of check-login.py, and the wrong tokens of check-forwarded.sh.
wrong="$(stack logs --no-log-prefix authelia | grep -c 'Unsuccessful 1FA')"
test "$wrong" -ge 3
seen="$(sed -n 's|^/check \([0-9]*\) refused.*|\1|p' "$work/pings")"
test "$seen" -gt "$((wrong + 20))"
grep -q "^/check/fail $seen refused" "$work/pings"

published="$(stack ps --format '{{.Ports}}' | grep -oE '[0-9a-f.:]*->' || true)"
if [ "$published" != "127.0.0.1:$WEB_PORT->" ]; then
	echo "unexpected published ports: $published" >&2
	exit 1
fi
echo "check-proxy-trust passed"
