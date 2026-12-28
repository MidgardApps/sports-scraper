#!/bin/sh
# Print "major" when the contract has a higher major version than on the base commit, and "same"
# otherwise. APP-HTTP-004 allows a breaking change with a new major version, and the shared check has
# no exception for one, so openapi.yml and check-ci-local.sh only report its findings then.
#   sh scripts/openapi-major.sh BASE_COMMIT
set -eu

major() {
	python3 -c 'import json, sys; print(json.load(sys.stdin)["info"]["version"].split(".")[0])'
}
before="$(git show "$1:api/openapi.json" | major)"
now="$(major <api/openapi.json)"
if [ "$now" -gt "$before" ]; then echo major; else echo same; fi
