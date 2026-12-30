#!/bin/sh
# Make the secrets of the login server, once, in the folder auth/. It prints the line for .env.
#   sh scripts/login-setup.sh
set -eu

cd "$(CDPATH='' cd -- "$(dirname "$0")/.." && pwd)"
AUTH="${AUTH_DIR:-auth}"
IMAGE="$(sed -n 's/^    image: \(authelia\/authelia:.*\)$/\1/p' docker-compose.prod.yml | sort -u)"

if [ -e "$AUTH/secrets" ]; then
	echo "$AUTH/secrets exists. A new storage secret would make the second factors unreadable" >&2
	exit 1
fi
umask 077
mkdir -p "$AUTH/secrets"
for name in session storage reset hmac; do
	openssl rand -hex 48 | tr -d '\n' >"$AUTH/secrets/$name"
done
openssl genpkey -quiet -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out "$AUTH/secrets/issuer.pem"
test -e "$AUTH/users.json" || echo '{"users": {}}' >"$AUTH/users.json"

# Authelia keeps a digest, and the API sends the secret itself.
made="$(docker run --rm --network none "$IMAGE" \
	authelia crypto hash generate pbkdf2 --variant sha512 --random --random.length 64)"
client="$(printf '%s\n' "$made" | sed -n 's/^Random Password: //p')"
printf '%s\n' "$made" | sed -n 's/^Digest: //p' | tr -d '\n' >"$AUTH/secrets/client.digest"
test -s "$AUTH/secrets/client.digest" || {
	echo "authelia gave no digest" >&2
	exit 1
}
echo "OIDC_CLIENT_SECRET=$client"
