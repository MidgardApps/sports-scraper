#!/bin/sh
# Remove the second factor of a person who lost the phone, with the commands of the login server itself.
# The service `people` writes an empty file NAME.ask in /resets. The answer is NAME.done, with one word:
# done or failed. This container has no network, and only it and the login server see the keys.
set -u

RESETS="${RESETS:-/resets}"
CONFIG="${CONFIG:-/config/configuration.yml}"
trap 'exit 0' TERM INT

login() {
	authelia storage user "$@" --config "$CONFIG" 2>&1
}

# Say whether the person has no factor now. The word for the codes tells apart that there were none.
drop() {
	said="$(login totp delete "$1")" || case "$said" in
	*'no TOTP configuration for user'*) ;;
	*) return 1 ;;
	esac
	login webauthn delete "$1" --all >/dev/null
}

while :; do
	for ask in "$RESETS"/*.ask; do
		test -f "$ask" || continue
		name="$(basename "$ask" .ask)"
		rm -f "$ask"
		word=failed
		case "$name" in
		'' | -* | *[!A-Za-z0-9._-]*) ;;
		*) if drop "$name"; then word=done; fi ;;
		esac
		# The other side reads only a file that is complete.
		echo "$word" >"$RESETS/$name.new"
		mv "$RESETS/$name.new" "$RESETS/$name.done"
		echo "second factor reset: $word"
	done
	sleep 1 &
	wait $!
done
