#!/bin/sh
# Back up the stack, encrypt the result for a key whose private half is somewhere else, and store it in
# a bucket (INFRA-DR-002). A failure ends with a non-zero exit, and then nobody calls BACKUP_PING_URL,
# whose service raises the alarm (INFRA-DR-007). No credential is an argument (INFRA-DR-009).
#   sh scripts/backup-offsite.sh            settings: .env.backup, see .env.backup.example
set -eu

cd "$(CDPATH='' cd -- "$(dirname "$0")/.." && pwd)"
SETTINGS="${BACKUP_SETTINGS:-.env.backup}"
test -f "$SETTINGS" || {
	echo "no $SETTINGS: copy .env.backup.example" >&2
	exit 1
}

value() {
	found="$(sed -n "s/^$1=//p" "$SETTINGS" | tail -n 1)"
	if [ -z "$found" ]; then
		echo "$1 is missing in $SETTINGS" >&2
		exit 1
	fi
	printf '%s' "$found"
}
url="$(value BACKUP_S3_URL)"
region="$(value BACKUP_S3_REGION)"
key_id="$(value BACKUP_S3_KEY_ID)"
key_secret="$(value BACKUP_S3_SECRET)"
public_key="$(value BACKUP_PUBLIC_KEY)"
ping_url="$(value BACKUP_PING_URL)"
test -s "$public_key" || {
	echo "no public key at $public_key" >&2
	exit 1
}

umask 077
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir "$work/gnupg"
name="sports-$(date -u +%Y%m%dT%H%M%SZ).tar.gpg"

sh scripts/backup.sh "$work/sports"
# SETTINGS_KEY opens the model keys that the database holds, so the settings belong to the backup.
cp "${ENV_FILE:-.env}" "$work/sports/env"
# The people who can sign in, their second factors, and the secrets that open them. The copy of the
# database comes from SQLite itself, because the login server may write at this moment.
auth="${AUTH_DIR:-auth}"
if [ -d "$auth" ]; then
	mkdir "$work/sports/auth"
	cp -R "$auth/secrets" "$auth/users.json" "$work/sports/auth/"
	if [ -f "$auth/db.sqlite3" ]; then
		python3 - "$auth/db.sqlite3" "$work/sports/auth/db.sqlite3" <<'PY'
import sqlite3
import sys

with sqlite3.connect(sys.argv[1]) as source, sqlite3.connect(sys.argv[2]) as copy:
    source.backup(copy)
PY
	fi
fi
tar -C "$work" -cf "$work/sports.tar" sports
gpg --homedir "$work/gnupg" --batch --quiet --trust-model always \
	--recipient-file "$public_key" --output "$work/$name" --encrypt "$work/sports.tar"

# If-None-Match makes the store refuse a name that exists. The settings of curl come from its input.
curl --config - <<CURL
url = "$url/$name"
upload-file = "$work/$name"
header = "If-None-Match: *"
aws-sigv4 = "aws:amz:$region:s3"
user = "$key_id:$key_secret"
fail
silent
show-error
retry = 3
max-time = 900
CURL
echo "stored $name ($(wc -c <"$work/$name") bytes)"

curl --config - <<CURL
url = "$ping_url"
output = "/dev/null"
fail
silent
show-error
retry = 5
max-time = 30
CURL
