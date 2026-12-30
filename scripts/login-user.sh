#!/bin/sh
# Who can sign in. The login server reads the file again at once, without a restart.
#   sh scripts/login-user.sh add NAME EMAIL reader|operator|admin [FULL NAME]
#   sh scripts/login-user.sh role NAME reader|operator|admin
#   sh scripts/login-user.sh reset-factor NAME
#   sh scripts/login-user.sh remove NAME
#   sh scripts/login-user.sh list
# The page /admin invites people by mail. This script makes the first admin.
# A new person has a random password that nobody knows, and chooses one with "Reset password?" on the
# login page. An operator and an admin also need a second factor, which the page asks for.
# reset-factor is for a person who lost the phone. Speak to the person first, because whoever knows the
# password can then set up a new factor.
set -eu

cd "$(CDPATH='' cd -- "$(dirname "$0")/.." && pwd)"
USERS="${AUTH_DIR:-auth}/users.json"
IMAGE="$(sed -n 's/^    image: \(authelia\/authelia:.*\)$/\1/p' docker-compose.prod.yml | sort -u)"
test -f "$USERS" || {
	echo "no $USERS: run scripts/login-setup.sh first" >&2
	exit 1
}

# The login server writes the file again as YAML when a person changes the password. Compose reads YAML
# and JSON, and the machine has it, so it turns both into JSON. A key with x- may hold anything.
load() {
	{
		echo 'services: {}'
		echo 'x-file:'
		sed 's/^/  /' "$USERS"
	} | docker compose --project-name login-user -f - config --no-interpolate --format json |
		jq -e '."x-file" | if (.users | type) == "object" then . else error("no list of people") end'
}

# The file is written in place, because the login server watches this one.
store() {
	new="$(cat)"
	test -n "$new"
	printf '%s\n' "$new" >"$USERS"
	# After it has read the file, the login server ignores changes for half a second.
	sleep 1
}

people="$(load)" || {
	echo "cannot read $USERS" >&2
	exit 1
}

# Stop when a word is not a role.
is_role() {
	case "$1" in reader | operator | admin) ;; *)
		echo "the role is reader, operator, or admin" >&2
		exit 64
		;;
	esac
}

case "${1:-}" in
add)
	name="${2:?name}" email="${3:?email}" role="${4:?reader, operator, or admin}"
	case "$name" in
	*[!a-z0-9._-]*)
		echo "a name has small letters, digits, and . _ -" >&2
		exit 64
		;;
	esac
	is_role "$role"
	if printf '%s\n' "$people" | jq -e --arg name "$name" '.users | has($name)' >/dev/null; then
		echo "$name exists" >&2
		exit 1
	fi
	# The cost is the one of deploy/authelia.yml.
	digest="$(docker run --rm --network none "$IMAGE" authelia crypto hash generate argon2 \
		--variant argon2id --memory 19456 --iterations 2 --parallelism 1 --random --random.length 64 |
		sed -n 's/^Digest: //p')"
	test -n "$digest"
	printf '%s\n' "$people" | jq --arg name "$name" --arg email "$email" --arg group "sports-${role}s" \
		--arg full "${5:-$name}" --arg digest "$digest" \
		'.users[$name] = {disabled: false, displayname: $full, password: $digest, email: $email, groups: [$group]}' | store
	echo "added $name as $role"
	;;
role)
	is_role "${3:?reader, operator, or admin}"
	printf '%s\n' "$people" | jq -e --arg name "${2:?name}" --arg group "sports-${3}s" \
		'if .users | has($name) then .users[$name].groups = [$group] else error("no such person") end' | store
	echo "$2 is $3 from the next sign-in on. Within 24 hours an open session ends by itself."
	;;
reset-factor)
	name="${2:?name}"
	printf '%s\n' "$people" | jq -e --arg name "$name" '.users | has($name)' >/dev/null || {
		echo "no such person" >&2
		exit 1
	}
	login() {
		${COMPOSE:-docker compose -f docker-compose.prod.yml} exec -T authelia \
			authelia storage user "$@" --config /config/configuration.yml
	}
	gone=""
	if login totp delete "$name"; then gone=yes; fi
	if login webauthn delete "$name" --all; then gone=yes; fi
	test -n "$gone" || {
		echo "$name has no second factor" >&2
		exit 1
	}
	echo "the next sign-in of $name sets up a new second factor"
	;;
remove)
	printf '%s\n' "$people" | jq -e --arg name "${2:?name}" \
		'if .users | has($name) then del(.users[$name]) else error("no such person") end' | store
	echo "removed $2. Within 24 hours an open session ends by itself."
	echo "Delete the calendar links and tokens of this person in /admin/acessos."
	;;
list) printf '%s\n' "$people" | jq -r '.users | to_entries[] | [.key, .value.groups[0], .value.email] | @tsv' ;;
*)
	sed -n '2,7p' "$0" >&2
	exit 64
	;;
esac
