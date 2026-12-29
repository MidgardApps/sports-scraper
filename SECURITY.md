# Security policy

## Reporting a vulnerability

Do not open a public issue for a vulnerability. Report it privately with GitHub private vulnerability reporting:
<https://github.com/MidgardApps/sports-scraper/security/advisories/new>. Describe the affected component and how to reproduce
the problem. Do not put a secret or personal data in the report.

## Disclosure timeline

- Acknowledgement within 7 days.
- A fix or a mitigation plan within 30 days.
- Coordinated disclosure: the advisory is published when a fixed release is available, or after 90 days from the report,
  whichever comes first. The reporter is credited unless they ask not to be.

Do not cite a release version in a badge answer; point at this process instead.

## Supported versions

Security fixes land on the default branch and ship in the next release. Older tags are not patched in place.

## Personal data

The catalog of races holds no personal data. The list of the people who can sign in does, and the README says what is stored
and for how long ("Manage people"). No log line and no answer of the API holds a password, a hash, or the link of a mail.

## What this covers

This repository's code, published images, and reusable workflows. A finding in a third-party base image is in scope when this repository publishes that base as part of its own image.
