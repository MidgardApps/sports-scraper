#!/bin/sh
# Keep the containers of this machine away from the machine itself. A container that somebody took over
# could otherwise try its SSH port, or ask the metadata service of a cloud for keys. Every stack of the
# machine is covered. It runs as root, before Docker starts, and again without harm.
#   sh deploy/container-firewall.sh          add the rules
#   sh deploy/container-firewall.sh remove   take them away
set -eu

METADATA=169.254.0.0/16
CHAIN=CONTAINER-GUARD

# Put a rule first in a chain, once.
first() {
	"$tool" -w -C "$@" 2>/dev/null || {
		chain="$1"
		shift
		"$tool" -w -I "$chain" 1 "$@"
	}
}
drop_jump() {
	while "$tool" -w -D "$@" 2>/dev/null; do :; done
}

for tool in iptables ip6tables; do
	# Docker keeps a DOCKER-USER chain that exists, and sends every packet of a container through it.
	"$tool" -w -N DOCKER-USER 2>/dev/null || true
	"$tool" -w -N "$CHAIN" 2>/dev/null || true
	"$tool" -w -F "$CHAIN"
	if [ "${1:-}" = remove ]; then
		drop_jump DOCKER-USER -j "$CHAIN"
		for bridge in docker0 br-+; do drop_jump INPUT -i "$bridge" -m conntrack --ctstate NEW -j REJECT; done
		"$tool" -w -X "$CHAIN"
		continue
	fi
	# The machine may open a connection to a container, which a published port needs. Not the other way.
	for bridge in docker0 br-+; do
		first INPUT -i "$bridge" -m conntrack --ctstate NEW -j REJECT
	done
	first DOCKER-USER -j "$CHAIN"
done
[ "${1:-}" != remove ] || exit 0

# At some providers the same address answers DNS, so that stays open.
for protocol in udp tcp; do
	iptables -w -A "$CHAIN" -d "$METADATA" -p "$protocol" --dport 53 -j RETURN
done
iptables -w -A "$CHAIN" -d "$METADATA" -j REJECT
