#!/bin/sh
# Every file has a licence (reuse lint, SC-LIC-003), and the licence gate of release.yml passes over the
# files of this checkout (SC-LIC-005). Only a tag runs that gate on GitHub, which is too late to learn that
# it fails. It matches every package, so the own name of a package-lock.json must not say AGPL-3.0: npm
# writes the licence of package.json there. Put the old line back until the gate can leave out a package.
# Usage: sh scripts/check-licenses.sh, after scripts/check-scaffold-local.sh, which fetches commondevops.
set -eu

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
TOOLS="$ROOT/.cache/commondevops"

uvx --from reuse==6.3.0 reuse lint --quiet
cmp LICENSE LICENSES/AGPL-3.0-only.txt
echo "reuse lint ok"

image="$(grep -o 'ghcr.io/pirlruc/ci-supply-chain@sha256:[0-9a-f]\{64\}' "$TOOLS/.github/workflows/common-supply-chain.yml" | sort -u)"
deny="$(sed -n "s/^ *license_deny_list: '\(.*\)'$/\1/p" .github/workflows/release.yml)"
test -n "$deny"

# Docker Desktop mounts no folder of /tmp.
work="$(mktemp -d "$ROOT/.cache/licenses.XXXXXX")"
trap 'rm -rf "$work"' EXIT
mkdir "$work/tree"
# The files that a checkout has: no virtual environment, no node_modules, no build folder.
git -c core.quotePath=false ls-files -co --exclude-standard | while IFS= read -r file; do
	[ ! -f "$file" ] || printf "%s\n" "$file"
done | tar --verbatim-files-from -T - -cf - | tar -xf - -C "$work/tree"
docker run --rm --network none -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$work/tree:/src:ro" -w /src \
	--entrypoint syft "$image" scan dir:. -q -o spdx-json >"$work/sbom.json"
SPDX_SBOM_PATH="$work/sbom.json" LICENSE_DENY_LIST="$deny" python3 "$TOOLS/scripts/license_gate.py"
echo "check-licenses passed"
