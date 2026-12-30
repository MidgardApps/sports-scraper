# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.9.0] - 2026-12-30

### Added

- A page for the second factor on the login address, linked from "Conta": set up an app with a QR code or a typed key, move to a new phone, and add or remove passkeys.
- "Repor segundo fator" in "Pessoas" for somebody who lost the phone. It needs a sign-in that is at most 10 minutes old, and the person gets a mail.
- A check in every pull request that no password, link, token, or key stays readable in the database or in a log.
- A weekly check that the read tokens of this repository end within 90 days.
- The image scan ignores two notices without an Alpine fix (CVE-2026-157324 and CVE-2026-120664), for the exact package versions and until 2027-01-13.

### Changed

- Times are chosen as hour and minute in 24 hours, in every browser language.
- The login page says that the switch "QR Code" shows the key for typing.
- A new or changed regulation gives the accumulated climb of a trail race when it states one next to the distance and the model missed it.
- Removing a person also removes the second factor.

### Fixed

- The local stack wrote the key of a calendar link to its log. The published images never did.
- "Copiar" says when the browser refuses to copy.

## [2.8.0] - 2026-12-30

### Added

- The menu "Administração" (`/admin`) for an admin, with "Pessoas", "Acessos", and "Modelos". "Estado" keeps "Resumo", "Por rever", and "Recolha". The old addresses lead to the new ones.
- Icons for the tabs of both pages and for every group of filters.
- A release checks itself: every image has to be in the registry, with the digest of the notes and a valid signature.
- A monthly list of images that a cancelled run left in the registry. It deletes nothing.

### Changed

- The start and the deadline of a distance are chosen as year, month, day, and time, as every other date.
- Mails leave only over TLS 1.3, from the app and from the login server. Restart Authelia after the upgrade (README, "Upgrade").
- FastAPI 0.168.4 and Vite 8.4.5.

### Deprecated

- `POST /api/v1/results/layout`. Skadi gets its own model for the columns of a list. The route stays for the whole of version 1 of the API.

## [2.7.0] - 2026-12-29

### Added

- The role admin (`sports-admins`). Only an admin opens "Modelos", "Acessos", and "Pessoas".
- The page `/ops/pessoas`: invite people by mail, see the state of each invitation, change roles, remove people, send a link for a new password, and lock a password.
- The service `people` in both Compose files. It alone writes the list of people of the login server, and only the API reaches it.
- `scripts/login-user.sh` can change a role (`role`) and remove a lost second factor (`reset-factor`).

### Changed

- An operator no longer sees the models and the tokens. Name an admin after the upgrade: `sh scripts/login-user.sh role NAME admin`.
- A changed role, a removal, or a locked password ends the open sessions at once.
- End every session once after the upgrade (README, "Upgrade"), because a removal cannot end one from before it.

## [2.6.0] - 2026-12-29

### Added

- The login page has the button "Voltar ao calendário" for a person who has signed in.
- `GET /api/v1/auth/start` sends a browser to the login at the public address of the app.

### Changed

- The types of race are above the list, below the search, so a phone shows them without the filter panel. In the panel, "Local" comes before "Quando".
- Every date filter starts yesterday. Older races show only with "Incluir passadas", with "Com resultados", or after a step back in the month.
- The mails of the login have clearer texts, and the mail about a change has a button to change the password.

### Fixed

- A person who signed in on the login page itself, for example after "Logout" or a mail for a new password, stayed on that page. Now the calendar opens.
- On wide screens, the name of a second factor covered its buttons in "Manage devices".
- The fields for the code were almost invisible in the dark theme.
- `scripts/login-user.sh` could not add, remove, or list people after somebody had changed a password, because the login server then writes the list as YAML.
- Mail programs painted the address in the green head of the mails blue, which nobody could read.

## [2.5.0] - 2026-12-29

### Added

- The login page has the name, the icon, and the colours of the app, in light and dark, and shows the domain.
- The mails of the login are in Portuguese and name the app and its address.

### Changed

- The web container stands between the tunnel and the login server. The route in the Cloudflare dashboard stays as it is.
- Browsers that ask for Portuguese without a country get the European texts at the login.

### Fixed

- The login server believed an address that a visitor invented. A stranger could avoid its limit for forgotten passwords and send many mails to a person. The lock after five wrong passwords was not affected.

## [2.4.0] - 2026-12-29

### Added

- `deploy/weekly-restart.timer`: the machine restarts on Sunday at 04:00 UTC when an installed update needs it.

### Fixed

- Many slow connections no longer block the web server for a minute. It takes 2048 connections in place of 128, and ends one that sends nothing for 10 to 15 seconds.

## [2.3.0] - 2026-12-29

### Added

- `scripts/watch-refusals.sh` and its timer: every hour, the number of refused logins and blocked requests goes to your monitoring service. Many of them, or a missing call, raise its alarm.
- `deploy/container-firewall.sh`: containers no longer reach the SSH port of the machine or the metadata service of a cloud provider.
- The API logs a refused token and a blocked client, without the address.

### Fixed

- The limits count a /64 network of IPv6 as one client. Before, each address of one internet connection had a count of its own.
- The README asked for a rate limiting rule that names the host. The free plan of Cloudflare has one rule for the whole domain, and it matches only the path.

## [2.2.1] - 2026-12-28

### Changed

- The project moved to <https://github.com/MidgardApps/sports-scraper>. The images are now `ghcr.io/midgardapps/sports-scraper-api` and `ghcr.io/midgardapps/sports-scraper-web`. Versions up to 2.2.0 stay under the old names.
- The source link, the address in the user agent, and the image labels name the new home.

### Fixed

- The weekly mutation run of the API works again. Its copy of the project had no contract and no test login.

## [2.2.0] - 2026-12-28

### Added

- Every page, also the one before the login, links the source code, as section 13 of the AGPL asks.
- The README says what a machine in a separate network has to allow, and which paths need write access.

### Changed

- The licence is AGPL-3.0-only from this version on. Versions up to 2.1.0 stay under GPL-3.0-only. `REUSE.toml` now has the format that the REUSE tool reads, and names the licences of the CAOP data and of the photos.

### Fixed

- `POST /api/v1/results/layout` passes on only the codes of a fixed list, such as `M40` or `DNF`. Before, a bib such as `F12` or a club such as `ACB21` could reach the model. The request is the same, and other codes are left out.

### Security

- An address of the API with a slash too many gives 404. Before, it was redirected to the same address with `http`, because the web proxy speaks http to the API, and a program would have sent its token again without encryption.

## [2.1.0] - 2026-12-28

### Added

- `POST /api/v1/results/layout` says which column of a list of results holds the name, the time, and the rank. A program sends the titles and masked values, and the server refuses a value that somebody could read. An answer is stored, so the next list of the same kind asks no model.
- A fourth model use, `results`, with `LLM_RESULTS_*` and its own place in `/ops/modelos`. It is off until its daily budget is above 0. `GET /api/v1/admin/models` lists it in the new field `more`, because `profiles` is a closed list for 2.x.

## [2.0.0] - 2026-12-28

### Added

- People sign in at an OpenID Connect provider, and its groups make them readers or operators. `docker-compose.prod.yml` has Authelia for that and a Cloudflare tunnel, both in the profile `internet`, with `scripts/login-setup.sh` and `scripts/login-user.sh`. Operators need a second factor.
- Tokens for programs and calendar links with a key of their own. They are stored as hashes and can be deleted, in `/ops/acessos`, in `/conta`, or with `python -m sports_api.tokens`.
- The local stack has a small identity provider for development.
- The off-site backup includes the login server.

### Changed

- **Breaking:** every route needs a login or a token, except the login and `/api/v1/health`, which tells a stranger only whether the database works.
- **Breaking:** the code lists that can grow, such as the sources, the job kinds, and the rejection reasons, are plain strings with the known codes in the description. The event type, the region, and the status of a job and of a submission stay closed for 2.x. An unknown code shows as it is.
- **Breaking:** `PUBLIC_URL` is required in the production file, and the containers of the proxy have fixed addresses (`WEB_ADDRESS`, `TUNNEL_ADDRESS`).
- A subscribed calendar needs a new address, which "Subscrever" makes.

### Removed

- **Breaking:** the shared operator key: `API_KEY` and the header `X-API-Key`.
- **Breaking:** the model variables from before 1.8.0, `LLM_*` and `LLM_ANALYSIS_*`. Rename them to `LLM_DEFAULT_*` and `LLM_REGULAMENTO_*`.

### Security

- The browser keeps the login in a cookie that no script can read, and a change from another site is refused.
- A forwarded client address counts only from the web container and the tunnel, and no longer from every host of the proxy network.

## [1.10.0] - 2026-12-28

### Added

- The page of a race links its results. For two weeks after a race, the crawler reads its page again and keeps the link when the page has one. Lap2Go, Recorde Pessoal, and Portugal Running link them. Only the address is stored. The results themselves are never read.
- `scripts/backup-offsite.sh` stores an encrypted backup in a bucket every night, and `deploy/` has its timer. A backup that fails is reported by the missing call to your monitoring service.
- Another Compose stack on the same machine can read the calendar over the private network `sports_catalog`.
- The deadlines page says when there are more phases than it can show.

### Changed

- markdownlint findings in the committed files fail the documentation check (DOC-LINT-003).
- A price, a climb, or another number that two sources give differently stays until one of them says something new. Before, the last source that was read won, so it could change on every crawl. The database keeps what each source said last (`event_sources.announced_facts`), so the upgrade runs one short migration.
- The interactive API documents are open only with `ENVIRONMENT=development`. The contract is `api/openapi.json`.
- The API writes no access log, because its lines had the address of the visitor.

### Fixed

- A reader of the change feed that began with a time can go on with the cursor alone. The cursors of 1.9.0 still work.
- A cursor with a number that is not finite gets a 400, not a 500.
- A race from 31 December to 1 January ends one day later, not a year before.
- The submission form accepts an address with a nine-digit number that is not a phone, and says why a submission was refused.
- The save button of the edit page works again after a save that ends in the same millisecond as the reading.
- A download tries every address of a site, IPv4 first, and the search for the address counts in the time limit.
- `/tmp` of both images has the right mode with every builder.

### Security

- A request body is limited to 1 MB, and to 10 MB for a regulamento.
- An unexpected error answers with a fixed text, and the log has only its type. Both could have held values of the database.
- At most 12 pre-fills wait at the same time, so they cannot take every thread of the server.
- A link that a model gives must be written in the document. Before, the word "regulamento" was enough as proof.

## [1.9.0] - 2026-12-24

### Added

- The edit page corrects the circuits of a race, one per line. A corrected list has its own lock (`circuits`), so no source or model changes it. The analysis of a regulamento can propose more circuits, and never removes one.

### Fixed

- A finished race whose page moves it to a coming day is no longer shown as over.
- Two sources that disagree no longer change the prices, the name, or the length of a distance on every crawl. The prices cover the phases of all sources.
- The phases of a distance that the organizer withdrew no longer open the sign-up of a race, and no longer appear in its page, in the filters, or in the deadlines.
- The deadlines leave out cancelled races and show the tidied name of a distance.
- A phase whose end moves forward no longer closes before it opens.
- Calendar files fold long lines, and a line end in a name cannot start a new line.
- A pre-fill that ran out of time stops reading and no longer spends a call of the model budget.
- An operator can correct a race while the crawler downloads its regulamento, and a slow track or document no longer holds a database connection.
- The submission form accepts addresses with a long number, such as those of Facebook events. It no longer takes them for a phone number.
- Races from a calendar file get their town. A comma in the place was read with its backslash, so the town was never found.
- A race near the Serra do Açor is no longer listed in the Azores, nor a "Corrida de Santana" or São João da Madeira in Madeira.
- The daily clean-up also forgets pages that nobody read for 180 days. Before, the cache only grew.

### Security

- PostgreSQL 18.7 replaces 18.6 in the Compose files. The new image has fixes for known High and Critical findings in its system packages.
- The images of the newest release are scanned every week, and their signatures are checked.
- The API key and the database address are left out when the settings are printed.
- A redirect to an address with a user name or a password is refused.
- The rate limiter forgets the client that was quiet longest, not the one that came first.

## [1.8.0] - 2026-12-24

### Changed

- The model variables say what they serve. `LLM_DEFAULT_*` (before: `LLM_*`) serves every use without its own, and `LLM_REGULAMENTO_*` (before: `LLM_ANALYSIS_*`) serves the reading of a regulamento.

### Deprecated

- `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_DAILY_BUDGET`, and `LLM_ANALYSIS_*` still work, also with the Compose file of an earlier release. A new name comes first. They go away in 2.0.0.

## [1.7.1] - 2026-12-24

### Security

- The API image no longer contains SQLite, which the app never used. This removes CVE-2026-154739 and CVE-2026-154740, which have no fixed version yet.

## [1.7.0] - 2026-12-24

### Added

- `/ops` has four tabs with their own addresses: `Resumo`, `Por rever`, `Recolha`, and `Modelos`. The last one chooses the provider, model, key, and daily budget of each use, and tests them.
- A padlock in the header takes the operator key on any page. With it, every race shows "Editar", and the edit page leads back to the same list and filters.
- `GET /api/v1/events` filters by `circuit`, and the facets count the races of each circuit.
- A race in a list carries its last day (`end_date`), its village (`locality`), the end of the sign-up (`enrollment_closes_at`), and the named circuits it counts for (`circuits`).
- The list and the cards show a photo of the municipality, the days, the village, each distance with its climb, the sign-up deadline, the price, and the circuits. A town without a photo gets a drawing of the type of race.
- The photos come from Wikimedia Commons under open licences and are served by this app. The event page and `/creditos` name the author, the licence, and the source.
- The crawler, the analysis of regulations, and the pre-fill can each have their own provider, model, key, and daily budget, in `.env` or through `/api/v1/admin/models`. Stored keys are encrypted with `SETTINGS_KEY`.
- With a key for the crawler, every new or changed race page passes through its model once. It fixes the spelling of names and adds the village and the named circuits.
- A Minha Corrida is read whole, from the list that its calendar loads, and Portugal Running month by month. With the opt-in, both add races, villages, and named circuits.
- `PROXY_SUBNET` moves the network between the web container and the API, so a second stack can run on the same machine. The default is still `10.213.77.0/28`.
- The `ops` workflow restores a backup into a separate stack and compares rows and triggers, and checks on the production Compose file that a forged `X-Forwarded-For` is ignored.
- A monthly run opens an issue 90 days before the Python or Node release in use reaches its end of life.

### Changed

- Every filter except the search, the order, and the view is in one panel: when, where, distance, type, price and sign-up, and more. On a phone it is a drawer.
- Without the operator key, `/ops` shows only the key form and the public state of the sources.
- `LLM_WORKER` is gone. The crawler uses its model whenever it has a key. To keep it off, leave `LLM_API_KEY` empty and set only `LLM_ANALYSIS_*` and `LLM_PREFILL_*`.
- The crawler reads regulations by rules only. The model reads them when the operator asks.
- A 422 answer names the field and the problem, and no longer repeats what was sent.
- React Router 8, Vite 8, ESLint 10, and jsdom 31 for the web app, and FastAPI 0.168.3 and Uvicorn 0.58.0 for the API.

### Fixed

- A race of several days, a deadline written only in a price phase, and a village named together with its municipality are read from the sources.
- A race of several days stays in the list, in "this weekend", and in a date filter until its last day.
- A village written with its district, such as "Pataias, Leiria", goes to its own municipality. A venue that ends in its town, such as "Tapada Real de Mafra", goes to that town. When a calendar writes only the district, a town in the name of the race decides, as in "São Silvestre de Sousel".
- A price of zero from a model counts only when the page says that the race is free.
- A race of 100 miles written as "100M" is no longer stored with 100 metres, and a race of 500 km is kept.
- "Lousa, Loures" is no longer taken for the town of Lousã.
- A malformed link in a page, a date that does not exist, and a value too large for the database are skipped or refused, and no longer end a crawl or give a 500.
- A search for `%` or `_` finds those characters, and no longer every race.
- The pre-fill no longer shares the database session of a request that already ended.
- An answer that the model cut short is an error, also in the OpenAI format.
- `LLM_PREFILL_DAILY_BUDGET` reaches the containers.
- No row stays locked while the model reads, so an edit during a crawl does not fail.

## [1.6.0] - 2026-12-23

### Added

- Every page of `GET /api/v1/changes` carries a `resume_cursor`, so a reader can stop at the end of the feed and resume from that point later.
- A merged change names the kept event and maps each removed distance to the kept distance that stands for it.
- `LLM_PREFILL_DAILY_BUDGET` (default 10) is the daily model budget of the public submission pre-fill, apart from the worker's budget.
- `python -m sports_api.cache_prune`, also a daily tick of the worker, deletes cached pages that have no row.
- The API sends its own security headers.
- `/ops` and the edit page have a "Sair" button. It forgets the operator key and every operator answer that the page had kept.
- The map of a shared `?view=map` link waits for "Mostrar mapa" before it asks openstreetmap.org for tiles. The choice lasts until the page reloads and is kept in memory only.

- `scripts/backup.sh` and `scripts/restore.sh` back up and restore the catalog, and `scripts/check-backup.sh` compares their stores with the Compose volumes and runs a round trip in the local gate and in the `ops` workflow. A restore refuses a database that holds rows unless `--force` is given, and it never disables triggers.
- The release attaches `release.env` with the digests of both images, and `docker-compose.prod.yml` pins every image by digest.
- `web/` is formatted with Prettier, and `format:check` runs in the node-quality job.

### Changed

- `API_KEY` needs at least 24 characters, and the API does not start with a shorter one.
- A wrong operator key gets 401 before the body is read as JSON fields, and only refused keys count against the rate limit.
- The change feed is paged by commit order with a new cursor format. Cursors from 1.5.0 are still read in this release.
- Fields in a response that hold a code from a list (such as sources, job kinds, and rejection reasons) stay closed lists until 2.0.0, which will open them (deviation APP-HTTP-006).
- `docker-compose.yml` has the hardening of `docker-compose.prod.yml`: read-only root filesystem, no capabilities, no new privileges, a process limit, and bounded logs.
- The web server gives `POST /api/v1/submissions/prefill` its own 150 second read timeout.
- Guardrails and scaffold are at 1.23.0. CI calls pydevops 4.0.3 (vulture, deptry, a derandomized Hypothesis profile), nodedevops 1.10.0 (strict tsconfig, knip, browser tests with axe on every pull request), commondevops v6.31.0 (shared policy, migration round trip with one row per table, version check before a release, digests in the release notes), and containerdevops 6.26.0 (image guard, security header checks in the Compose smoke).
- A release builds and signs both images in the run of the tag push, so nobody publishes the release again by hand.
- The weekly mutation jobs start Postgres, read the floor from the pinned guardrails, and take mutmut and StrykerJS from the lock files.
- `SECURITY.md` names private vulnerability reporting and the disclosure timeline. The licence deny lists also refuse licences that cannot join a GPL-3.0-only work.
- `api/scripts/build_gazetteer.py` is now `python -m scripts.make_gazetteer`, and two modules and two test files were renamed so the dead-code check reads them.
- The source list of `/ops` comes from the runs, jobs, and health that the API returns. A source that the web app does not know shows its code.
- The web image no longer names its nginx version, allows no inline styles, names one tile host, and sends `Cross-Origin-Opener-Policy` and `Cross-Origin-Resource-Policy` as `same-origin`.
- The browser tests check WCAG 2.2 AA with no violation of any impact, a keyboard-only path, a 320 px width, and the headers of the built image. A console error, a page error, or a failed request fails a test, and map tiles never reach the network.
- Every web function and test stays at cyclomatic complexity 8 or under, and ESLint fails above it.

### Removed

- The copies of `openapi-diff.sh`, `fetch-verified.sh`, `check-mutation-score.py`, `web/scripts/coverage-summary.mjs`, and the unused `edition_of`, `LimitQuery`, and PyYAML dependency.

### Fixed

- A crawl that started before a reader's last page and committed after it no longer slips behind the cursor of `GET /api/v1/changes` or `updated_since`. Rows are stamped when they commit.
- The public pre-fill no longer writes the page it reads to the cache volume. It stops after 25 seconds with 504 `prefill_timeout`, and the database transaction ends before the model call.
- A submission field longer than its column gets 422 instead of 500.
- The API believes a forwarded client address only from the web container. Web and API share a `proxy` network with a pinned subnet (10.213.77.0/28), and `FORWARDED_ALLOW_IPS` names only that subnet, so the worker or another container can no longer forge `X-Forwarded-For` to get around the per-client limits. `scripts/check-forwarded.sh` checks it in the local gate against both Compose files.
- A redirect to another host is followed hop by hop through the address checks and with the per-site delay. Pages are fetched only on ports 80 and 443, and a proxy named in the environment is ignored.
- Approving a submission locks it and takes the worker lock. A race stored in between gets 409 instead of 500.
- An operator edit keeps the stored opening time of a phase that omits it.
- The cursor of `sort=distance_km` keeps the exact distance.
- A refreshment point or a T-shirt line on a finishers.com page is no longer read as a distance.
- The per-host memory of the HTTP client, robots.txt, elevation, and model transports has a size limit, an expiry, and a lock.
- The extensions are pinned to a version, and new indexes cover the approved event of a submission, the change feed order, and the price sort.
- "A chave não foi aceite" shows only when the API refuses the key (401 or 403). Any other failure of `/ops` offers a retry. A key that the API answers with 401 is forgotten, and the key form comes back.
- The edit link on a race appears as soon as the operator key is set, without a reload.
- Race links encode the slug, and a calendar file link from the API must be an http(s) address or a path on the API.
- A missing asset is no longer cached as immutable for a year.

## [1.5.0] - 2026-12-22

### Added

- A "Mais perto" sort lists the nearest races first, from the operator's location or the chosen town. Races without coordinates come last. The API accepts `sort=near` and falls back to date order without a location or town.
- The submit form can read a race page: paste its address and the form fills in what the page states. The endpoint is `POST /api/v1/submissions/prefill`. It stores nothing, allows 5 requests a minute per client, and asks the model only when the page rules miss the day or the town. A page that does not name the town still fills the rest.

### Changed

- The submit form marks its required fields with *, offers the district as a list and the town as a search that also sets the district and region, and picks the date as year, month, then day.
- The calendar's month filter picks a year, then an optional month, in the same look as the submit form. A year alone covers the whole year.
- The detail page shows the place once: the meeting place, when known, then the town, in one link to Google Maps. A race without a known town or district says "Local por confirmar" and has no map link.

### Fixed

- The distance table of the detail page fits a phone screen, so the price and closing day show without scrolling sideways.

## [1.4.0] - 2026-12-21

### Added

- A model must quote the document for each fact it proposes. The server looks for the quote in the text, and drops the facts, distances, and prices it cannot find. The analysis shows each quote next to its proposal, in `evidence` and `distance_evidence`.
- The meeting place of a race, `logistics.start_place`, read from the regulations by a model or entered by the operator. The detail page opens it in Google Maps. Without it, the map shows the town, and a note says to confirm the place in the regulations.
- `/ops` lists the upcoming races without distances or prices, or with facts read by a model, with links to open or correct each one. The endpoint is `GET /api/v1/admin/review`.
- The detail page compares the distances in a table: length, climb, current price, and closing day. A row shows the details of its distance.
- `LLM_WORKER=true` lets the worker ask the model when it reads a page. It is off by default, so the model only reads what the operator sends.

### Changed

- With the operator's location, the list shows how far each race is and keeps every race. A radius is applied only when one is chosen.

### Fixed

- The distance to a race no longer shows extra spaces, as in "a     183,7 km".
- A page that fails, or a browser that blocks site storage, shows a message and a reload button instead of a blank page.

- Opening a race right after a filter was moved no longer jumps back to the list.
- In the local `docker-compose.yml`, the API gets `SCRAPER_PRIVATE_NONCOMMERCIAL`. Without it, the analysis could not read regulations from the sites that need this setting.

## [1.3.0] - 2026-12-21

### Added

- The operator can correct a race at `/events/<id>/editar`: its facts, place, links, logistics, distances, and prices. A corrected field is locked, so later syncs do not change it until the operator releases it. The endpoints are `GET` and `PATCH /api/v1/admin/events/{id}`.
- With a model configured, that page can read the regulations of a race from its link or from a PDF of at most 10 MB. The model only proposes, the operator picks what to keep, and the PDF is not stored. The endpoint is `POST /api/v1/admin/events/{id}/analysis`. `GET /api/v1/admin/capabilities` says if a model is configured.
- Each type of race has its own colour and icon in the list, the cards, the map, the calendar, and the deadlines. The colours pass contrast and colour-blind checks in both themes, and a label always comes with them.
- A marker on the map is a ring that shows the share of each type and the number of races.
- The deadlines page can be filtered by type. `GET /api/v1/calendar/enrollments` returns `event_type` in each row.
- Quick dates for this weekend, the next 30 days, and this month.
- The web app has an icon, also when it is added to a home screen.
- `/ops` lists pairs of races that may be one, with both sides next to each other. The operator keeps one of them, or says that they are different races. The worker never merges stored races. The endpoints are `GET /api/v1/admin/merge-suggestions`, `POST /api/v1/admin/merge-suggestions/dismiss`, and `POST /api/v1/admin/events/merge`.
- The id and slug of a merged race keep working in event addresses, `?ids=`, `?event_ids=`, calendars, and saved favourites. The answer carries the id of the race that was kept, and the change feed reports `merged`.
- `LLM_PROVIDER=anthropic` uses the Claude API. The default, `openai`, still works with any compatible server, and no longer needs one that knows schemas.
- `docker-compose.prod.yml` runs the published images on one virtual machine. Only the web app is published, on the loopback address, and the README explains the SSH tunnel, upgrades, and backups.
- The worker and web containers have a health check. The worker is unhealthy after 30 minutes without progress.

### Changed

- The calendar shows the month to the right of the list on wide screens, with dots for the types on each day.
- Cards start with the date. The registration status has a neutral style, so it is no longer confused with a type.
- Filter options that have no races are dimmed, districts show their number of races, and on phones a button closes the filters and goes to the results.
- Pages of servers that send `Last-Modified` and no `ETag` are no longer downloaded again when they did not change.
- The API and the worker share one cache directory, `/opt/sports/.cache`, also as the default of the image.
- The model gets the exact shape of the answer and the allowed codes. One wrong distance no longer discards the whole answer.
- The model can add distances and first prices that the source does not list, and give a type to a race of unknown type. It never replaces a stored value.
- A document that the model cannot read is tried again after 6 hours, 1 day, and 3 days, and then only when its text changes. It used to be tried at every sync.
- Two sources that write a race name differently now give one race. Editions, years, and short forms such as "S. Silvestre" are ignored. Different towns, numbers, or age groups keep races apart. `FUZZY_LINK_THRESHOLD` and `FUZZY_SUGGEST_THRESHOLD` now have an effect.

### Fixed

- The deadlines page no longer stops at 200 rows.
- An unexpected error no longer ends the worker. It tries again after 1 minute, and after up to 15 minutes while the error persists.
- A job that was running when the worker stopped is closed at the next start, not after two hours.
- A race whose calendar entry says nothing about its type gets the type in the title of its page.
- Menus, footers, and scripts are no longer sent to the model as page text.
- Times that the model gives without a zone are Lisbon time, and a phase that closes on a day closes at the end of it.
- A race that one source lists without a town is found again when the town is in its name.
- Names from the federation calendar no longer start with "Homologação por concluir".
- Approving a submission refuses a race that is already listed under a similar name.
- A favourite is removed only when its race no longer exists, not when a request fails.

## [1.2.0] - 2026-12-19

### Added

- The change feed reports status changes, such as a race that is over or no longer confirmed, and facts found in the page or regulations of a race.
- `price_tier_updated` also reports a phase between the lowest and highest price. Its values then name the phases, such as `2:1700`.

### Changed

- `updated_at` moves only when a published fact of the race, a distance, or a price changes. `updated_since` no longer returns races that were only read again.

### Fixed

- When a page announces the next edition of a finished race, the new edition is a new event with the same `series_key`. It no longer overwrites the old date, regulations, and results, nor stays `completed` or `cancelled`.
- A page without a federated price or insurance keeps the stored ones. A phase that its only source renamed or withdrew before it closed is removed.
- The worker no longer rewrites every past event once a minute.
- A race that an operator approved stays confirmed. The migration restores the ones marked `unconfirmed` by mistake.
- A distance that the organizer withdrew no longer matches filters, facets, or the distance sort.
- Refreshing one event fails when a source cannot be read, and names it. The other sources are kept.
- `LLM_DAILY_BUDGET` is counted in the database, so a restart does not start it again.
- When sources disagree about a date, the race keeps its date until one of them changes what it says. Before, each sync moved it twice and reported both moves.
- Text inside scripts is no longer read as page text. It marked races as cancelled, and the migration restores them.
- A single-race site of `islands.yml` gives the day it repeats most, not the first date on the page.
- The local gate runs in its own Compose project, so it no longer replaces a running stack.

## [1.1.0] - 2026-12-19

### Added

- Search discovery: once a week the worker follows the sites that races link to and the sitemaps of the open sources, checks each page, and adds the races that no calendar carries. It needs no key. `SEARCH_MAX_URLS_PER_RUN` and `SEARCH_MIN_CONFIDENCE` set its limits. `GET /api/v1/admin/discovery-runs` and `/ops` count the pages turned down by reason.
- With `SEARCH_API_KEY`, discovery also asks Tavily or Brave, at most `SEARCH_MAX_QUERIES_PER_DAY` times. Nothing is sent without a key, and result lists are never stored. `queries_used` on each discovery run shows the cost.
- A place given as a parish, such as `Querença` or `Leça da Palmeira`, resolves to its municipality when only one place in the country has that name. `scripts/make_gazetteer.py` rebuilds the tables from the official map.
- Events have the edition number, the championships and circuits they count for, the timing company, chip timing, pacers, and a short code of the organizer. Each distance says whether it is for children or juniors, and its minimum age. The page of a race shows them.
- `GET /api/v1/series?q=` lists race series with their editions, years, and towns. The name is not an identity: towns can share one.
- Series keys ignore editions written as `27.ª`, `XII`, `12.ª Edição`, or `ed. 12`. The migration rewrites stored keys and marks only the changed events as updated.
- The web server forwards `/api/` to the API, so the browser uses one address. Mount your own `api-upstream.conf` when the API is elsewhere. The API sees the address of the visitor, and its rate limits apply per visitor.
- The API document lists the codes of modalities, regions, registration states, sources, and runs. A code without a Portuguese label no longer builds.
- Sources on by default: WeRun, Runporto, Maratona Clube de Portugal, and the athletics associations of Porto, Algarve, Coimbra, and Madeira. `docs/sources.md` has the dated verdict of each site.
- Opt-in sources: the portal of the national federation and All4Running.
- A single-race site in `islands.yml` gives its event from the date it announces, in Portuguese or English.
- `raw_cards_found` and `pages_fetched` on scrape runs and source health. OpenAPI is now 1.1.0.
- `SCHEDULE_ENABLED=false` keeps the worker from crawling on its own. Jobs queued by hand still run. Smoke and local checks use it, so they no longer call real sites.
- `PAGE_CAP` (default 20) limits the calendar pages followed per source.
- A source whose calendar was read but gave no event ends as `warning`, with the number of cards seen. An empty feed is still a success.
- Places such as `Baltar, Paredes` resolve to the municipality, district, and region.
- `DETAIL_PAGE_CAP` (default 60) limits event pages per source and run. Pages never read come first, then the oldest. Races within 30 days are read again daily, others weekly.

### Changed

- Race dates show the weekday. The page of a race shows its distances as buttons, and its first button is the registration or, without one, the official page.
- The menu has labels on a phone. A skip link passes the filters. The submission form says what is required and cannot be sent twice.
- The map is created once. New filters replace the markers and keep the place and zoom; only a region change or `Ver região toda` moves it. A concelho button opens its place on the map.
- The map and the month view read every page of results, not only the first 50 races.
- Distance, climb, and price limits show their unit, wait until the value settles, and treat the end of the scale as no limit. The smallest distance stays at or below the largest.
- The race page leaves out facts the source does not give, instead of showing 0. Dates and times show in Lisbon time.
- Each source commits on its own, so a crash keeps the sources before it and `/ops` shows progress. The advisory lock has its own connection.
- One scrape run covers all pages of a source.
- An event that a source lists again leaves the `unconfirmed` state. An event is unconfirmed after two missed syncs.
- The worker runs a full sync every 48 hours and a refresh of near events every 24 hours. `SYNC_INTERVAL_HOURS` and `REFRESH_INTERVAL_HOURS` change that. It was daily and every 6 hours.
- The worker sends `If-None-Match` and reuses the stored body on a 304.
- Compose passes the `LLM_*`, `SCRAPER_PRIVATE_NONCOMMERCIAL`, delay, and interval settings to the worker.

### Fixed

- A race opened from the middle of the list starts at the top of its page.
- The calendar, the map, and `/ops` no longer move while they load, and the calendar does not claim an empty month before the races arrive.
- `/ops` reports a moderation decision that the API refused.
- A redirect or a linked document can no longer reach a Tier 1B host while `SCRAPER_PRIVATE_NONCOMMERCIAL` is off.
- A page that reserves its text with a `tdm-reservation` meta tag is not read. A response body that takes more than 60 seconds is given up.
- JSON-LD under `@graph`, with several types, or beside a node that does not fit is read. One odd node used to hide every event of the page.
- A source identity longer than its column is stored as a digest, so the event is no longer lost. `Brunch` no longer counts as a run.
- The points of the 30 island municipalities were rounded and up to 9 km away. All 308 now come from the official map, and stored events are moved.
- Map tiles and the location button work in the web image. The policy blocked the tile address and the location.
- The registration filter returns the races whose card shows that state. `upcoming` also returned open races, and `unconfirmed` returned everything.
- Choosing a modality clears a distance group it cannot have, and the month field follows the filters.
- Municipalities with the same name in two regions, such as Lagoa, have their own place on the map.
- Races of the federation portal are stored. A certification code that the database refuses was set on them.
- `fpatletismo` read a page without a calendar. It now reads the federation portal, and is opt-in because of the portal's terms.
- JSON-LD events typed `Event` are read, and one without a date no longer fails the page.
- Prices written as `10km: até 31 de outubro 11€` belong to that race, and phases shared by two races are joined.
- A link to a list of entrants is no longer taken for the registration link.
- Links returned by the LLM are checked against subdomains of denied hosts too.
- A refused request says whether `robots.txt`, a TDM reservation, or the personal data rule stopped it.
- Lap2Go, Recorde Pessoal, Trilho Perdido, and Xistarca have their own parsers, with races, start times, and price phases. Lap2Go and Recorde Pessoal gave no event before.
- Trilho Perdido and Recorde Pessoal read every calendar page and leave cycling out.
- Event pages take lengths from race lines only, so an aid station at 5 km is no longer a race.
- A single source can correct the name, type, and place of its event. Names written in capitals are shown in title case.
- `Calheta` and `Lagoa (Açores)` resolve in the gazetteer.
- A price phase that states no opening day opens on the day it was first seen.
- Races that ended more than 30 days ago are not stored.

- A failed or over-budget LLM call is retried. It was cached as done. The cache key is now the visible text, the model, and the prompt version, per document URL.
- A page that does not state a value keeps the stored one. Before, a re-scrape erased elevation, cutoff, and points. Distances are switched off only by a complete page of the event's only source.
- Failures on event pages, regulamentos, and LLM calls are listed on the scrape run.
- An event page is merged under its calendar entry, so a different identifier no longer creates a duplicate, and page text no longer marks a race as youth-only.
- Refreshing one event no longer stores the first entry of the calendar page instead.
- The same race from two sources is merged when one of them omits the municipality.
- Policy text about cancelled enrollments no longer cancels a race.
- A response other than 200 fails the run. Its body is no longer parsed as a calendar.
- Subdomains of a denied host are denied, and `cronosport.pt` is now on the list.
- An unreachable robots.txt, or one that answers 429 or 5xx, refuses the host for 30 minutes. Robots redirects are followed and `Crawl-delay` is honoured up to 60 seconds.

## [1.0.1] - 2026-12-18

### Fixed

- Configured distroless multi-arch `verify_command` in `images.yml` (`/usr/local/bin/python --version` and `/usr/sbin/nginx -v`) so signed `linux/amd64` + `linux/arm64` GHCR publishing verifies without `/bin/true`.
- Switched `release.yml` supply-chain job to a digest-pinned public GHCR Ubuntu image so tag releases attach SBOMs without private package access.

## [1.0.0] - 2026-12-18

### Breaking Changes

- Focused `sports-scraper` on the zero-PII Portuguese running and trail running event catalog. Removed `race_results`, `result_links`, `historical_event_stats`, `tracked_entities`, `/api/v1/results/*`, `/api/v1/tracked/*`, and the `/tracked` web route (owned by the separate Team & Athlete component).
- Unified `has_results` / `has_results_link` filters into `has_results_link` and bumped OpenAPI `info.version` to `1.0.0`.

### Added

- Event metadata (`guia_do_atleta_url`, `news_url`, `results_published_at`, `coords_precision`, `series_key`), full distance attributes (`start_datetime`, `max_altitude_m`, `surface_type`, `course_map_url`, `max_participants`, `is_active`), and multi-tier pricing windows with `federated_price_cents` and `insurance_cents`.
- `event_changes` table and `GET /api/v1/events/changes?since=...&event_ids=...` feed for downstream notifications.
- Batch UUID and incremental sync parameters (`ids=`, `updated_since=`) on `GET /api/v1/events`.
- Moderated community race submissions (`POST /api/v1/submissions`, `/api/v1/admin/submissions*`) and `/api/v1/admin/runs`.
- Complete 308 Portuguese municipality centroids (Mainland Portugal, Madeira, and Azores) with alias normalization.
- Tier 1A calendar adapters (`atrp`, `islands`, `lap2go`, `trilhoperdido`, `recordepessoal`, `xistarca`, `fpatletismo`), opt-in Tier 1B adapters gated by `SCRAPER_PRIVATE_NONCOMMERCIAL=true`, full modality and sub-discipline classification, and hash-cached server-side LLM structured extraction with offline evaluation.
- Overhauled Tailwind web explorer with responsive mobile filter drawer, live facet counts, toggle-off chips, debounced inputs, month-navigation calendar, clustered municipality map popups, upgraded detail & SVG elevation chart, batch `/agenda`, `/prazos`, memory-only `/ops` status dashboard, and `/submit` form.

### Fixed

- Eliminated N+1 queries and full-table scans in `present.py`, `health.py`, and `pipeline_status.py`; added PostgreSQL GIN/B-tree indexes.
- Soft-deactivated removed distances instead of hard-deleting them, properly tracked `ScrapeRun.events_seen`/`events_new` and `Event.source_count`, reused a single SQLAlchemy engine in the worker, and separated Alembic migrations into a Compose init service.
- Hardened `SafeClient` with streaming `body_limit_bytes` enforcement, strict `http`/`https` URL validation, DNS IP pinning, `DENY_HOSTS` on `robots.txt`, TDM opt-out detection, rate limiting on elevation/admin endpoints, and nginx security headers.

## [0.1.0] - 2026-12-16

### Added

- API and web app for a calendar of road and trail running events in Portugal.
- PostgreSQL schema, scheduled ingestion, OpenAPI response models, and a generated web client.
