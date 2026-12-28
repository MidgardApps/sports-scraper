#!/bin/sh
# Who can sign in. The login server reads the file again at once, without a restart.
#   sh scripts/login-user.sh add NAME EMAIL reader|operator [FULL NAME]
#   sh scripts/login-user.sh remove NAME
#   sh scripts/login-user.sh list
# A new person has a random password that nobody knows, and chooses one with "Reset password?" on the
# login page. An operator also needs a second factor, which the page asks for.
set -eu

cd "$(CDPATH='' cd -- "$(dirname "$0")/.." && pwd)"
USERS="${AUTH_DIR:-auth}/users.json"
IMAGE="$(sed -n 's/^    image: \(authelia\/authelia:.*\)$/\1/p' docker-compose.prod.yml)"
test -f "$USERS" || {
	echo "no $USERS: run scripts/login-setup.sh first" >&2
	exit 1
}

# The file is written in place, because the login server watches this one.
store() {
	new="$(cat)"
	test -n "$new"
	printf '%s\n' "$new" >"$USERS"
}

case "${1:-}" in
add)
	name="${2:?name}" email="${3:?email}" role="${4:?reader or operator}"
	case "$name" in
	*[!a-z0-9._-]*)
		echo "a name has small letters, digits, and . _ -" >&2
		exit 64
		;;
	esac
	case "$role" in reader | operator) ;; *)
		echo "the role is reader or operator" >&2
		exit 64
		;;
	esac
	if jq -e --arg name "$name" '.users | has($name)' "$USERS" >/dev/null; then
		echo "$name exists" >&2
		exit 1
	fi
	# The cost is the one of deploy/authelia.yml.
	digest="$(docker run --rm --network none "$IMAGE" authelia crypto hash generate argon2 \
		--variant argon2id --memory 19456 --iterations 2 --parallelism 1 --random --random.length 64 |
		sed -n 's/^Digest: //p')"
	test -n "$digest"
	jq --arg name "$name" --arg email "$email" --arg group "sports-${role}s" --arg full "${5:-$name}" --arg digest "$digest" \
		'.users[$name] = {disabled: false, displayname: $full, password: $digest, email: $email, groups: [$group]}' \
		"$USERS" | store
	echo "added $name as $role"
	;;
remove)
	jq -e --arg name "${2:?name}" 'if .users | has($name) then del(.users[$name]) else error("no such person") end' "$USERS" | store
	echo "removed $2. Within 24 hours an open session ends by itself."
	echo "Delete the calendar links and tokens of this person in /ops/acessos."
	;;
list) jq -r '.users | to_entries[] | [.key, .value.groups[0], .value.email] | @tsv' "$USERS" ;;
*)
	sed -n '2,5p' "$0" >&2
	exit 64
	;;
esac
