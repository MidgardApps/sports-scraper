# sports-scraper

A zero-PII catalog of road running, trail running, walking, cross-country, track, and OCR events in Portugal (Mainland Portugal, Madeira, and the Azores).

Two packages live in this repository and deploy separately:

- `api/` is the ingestion worker, PostgreSQL schema, and HTTP API (`/api/v1`, described in `api/openapi.json`).
- `web/` is the Tailwind React web application (explorer, calendar, map, detail, `/prazos`, `/agenda`, `/submit`, `/ops`, `/admin`, `/creditos`, `/conta`, the pages behind the links of a mail (`/convite`, `/palavra-passe`), and the correction page `/events/<id>/editar`). It talks to `api/` only over HTTP.

## Data

Municipality centroids for all 308 Portuguese municipalities (Mainland Portugal, Madeira, and the Azores) are bundled in `api/src/sports_api/data/concelhos.csv` from the Carta Administrativa Oficial de Portugal (CAOP 2025, Direção-Geral do Território, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Polygon outlines are not included.

Source eligibility, `robots.txt` / ToS reviews, opt-in Tier 1B gating (`SCRAPER_PRIVATE_NONCOMMERCIAL=true`), and permanently denied hosts are documented in [docs/sources.md](docs/sources.md).

The photo of each municipality comes from Wikimedia Commons under CC0, the public domain, CC BY, or CC BY-SA. The app serves its own copies from `web/public/places/`, so a visitor makes no request to Wikimedia, and `/creditos` names every author, licence, and source. `api/scripts/place_photos.csv` holds the chosen file of each municipality. To change one, edit its line, delete its picture, and run `uv run python -m scripts.make_place_images` in `api/`.

## Who can read and change the catalog

Every page and every route needs a login, except the login itself, the link of an invitation or of a new password, and `/api/v1/health`, which only says whether the service works. People sign in at an OpenID Connect provider, and its groups give the role:

| | Reader (`sports-readers`) | Operator (`sports-operators`) | Admin (`sports-admins`) |
|---|---|---|---|
| Read the calendar, submit races, own calendar links | yes | yes | yes |
| `/ops`: summary, review, crawls, and corrections | | yes | yes |
| `/admin`: people, tokens, and language models | | | yes |
| Second factor | optional | needed | needed |

The server refuses these routes too, not only the page. The browser keeps one cookie that no script can read, for 24 hours.

A program sends a token as `Authorization: Bearer <token>`. An admin makes it in `/admin/acessos`, and it is shown once. A token has at most the rights of an operator, never of an admin. A calendar app cannot sign in, so "Subscrever" makes an address with a key of its own. That key opens the calendar files and nothing else. Its owner deletes it in `/conta`, and an admin in `/admin/acessos`. The database holds only a hash of each token and key.

On your own computer, `docker compose up` also starts a small provider that signs you in with one click as a reader, an operator, or an admin. Open the app at `http://127.0.0.1:5173`, not at `localhost`: the login comes back to that address.

## Corrections by the operator

An operator chooses "Editar" on any race. The edit page leads back to the list you came from. Each field that you change is locked: the sources no longer change it until you choose "Soltar".

With a model for the regulations, the page can also read them, from the stored link or from a PDF. The text goes to the configured provider. The answer is a proposal: nothing is saved until you accept it and save. Scanned PDFs without text cannot be read. Each reading counts towards the daily budget of that use.

The model must quote the document for every fact it proposes, and the server drops any fact whose quote it cannot find in the text. Each proposal shows its quote, so you can check it before you accept it.

"Estado" (`/ops`) is about the races and has three tabs: "Resumo" (what waits, recent failures, and the state of the sources), "Por rever" (submissions, possible duplicates, and races to check), and "Recolha" (start a crawl, and what the last ones did).

"Administração" (`/admin`) is about the service, and only an admin sees it: "Pessoas" (who can sign in, see [Manage people](#manage-people)), "Acessos" (the tokens and calendar links), and "Modelos" (see below). The addresses from before version 2.8.0 lead there.

"Por rever" lists the upcoming races without distances or prices, or with facts read by a model, with links to open or correct each one.

## Language models

Four uses can each have their own provider, model, key, and daily budget:

| Use | Variables in `.env` | What it reads | Suggested model |
|-----|---------------------|---------------|-----------------|
| `worker` | `LLM_WORKER_*` | Every new or changed race page of a crawl, once | `gemini-3.1-flash-lite` or `claude-haiku-5-5` |
| `analysis` | `LLM_REGULAMENTO_*` | The regulations of one race, when the operator asks | `gemini-helium` or `claude-sonnet-5-6` |
| `prefill` | `LLM_PREFILL_*` | A page that a visitor pastes in `/submit` | `gemini-3.1-flash-lite` or `claude-haiku-5-5` |
| `results` | `LLM_RESULTS_*` | The column titles and masked values of a list of results, when a program such as Skadi asks | `gemini-3.1-flash-lite` or `claude-haiku-5-5` |

`LLM_DEFAULT_*` serves every use that has no variables of its own, so one key is enough for all four. A use with another provider needs its own model and key: the default key is never sent to another provider. The key of one use serves only that use.

Choose them in `/admin/modelos`, or in `.env` (see [.env.example](.env.example)). A choice stored by an admin comes first and needs no restart. Its key is encrypted with `SETTINGS_KEY`, never leaves the server again except to its provider, and is not used for another provider. Gemini counts its quota per Google Cloud project, so a key that must be limited on its own comes from its own project. Back up `SETTINGS_KEY` apart from the database: without it the stored keys cannot be read, and the server uses `.env` again.

As soon as the `worker` use has a key, a crawl sends race pages to that provider. The model fixes the spelling of names, adds the village and the named circuits, and fills facts that the rules missed. It cannot rename a race, every other fact needs a quote from the page, and fields that you corrected stay. When the call fails or the budget is spent, the result of the rules stays and the page is tried again later.

The `results` use answers `POST /api/v1/results/layout`, for programs with a token only. It is deprecated since version 2.8.0, because Skadi gets its own model for this. The route stays for the whole of version 1 of the API.

The use says which column of a list holds the name, the time, and the rank. A list names every runner, so it never comes here: the program sends `Aaaa Aaaaa` for a name and `9:99:99` for a time, and the server refuses a value that somebody could read. An answer is stored for the platform and the titles, so the next list of the same kind asks no model. The use is off until `LLM_RESULTS_DAILY_BUDGET` is above 0.

## Submitting a race

`/submit` sends a race for the operator to approve in `/ops`. Paste the address of the race page and the form fills in what the page states; check it before sending. The page is read with the crawler's rules. When those miss the day or the town and a model is configured, the model reads the page too, and that counts towards a small budget of its own. Everyone who can sign in can do this, at most 5 times a minute.

## Privacy

The app sends no data to a third party until the reader asks. The map is the one exception: tiles come from
`tile.openstreetmap.org`, and the browser asks that host only after "Mostrar mapa" is pressed. The host learns the
address of the reader and the area on screen. The page keeps two values in the browser: the saved races and the theme
(`docs/ai-agent-handoff.md` lists them).

## Test deployment on a virtual machine

`docker-compose.prod.yml` runs the published images on one machine, such as a Google Cloud VM. It publishes only the web app, and only on `127.0.0.1` of the machine, so the firewall needs no open port. The next section opens it to people.

1. Create a VM with at least 2 GB of memory, a persistent disk, and [Docker Engine with Compose](https://docs.docker.com/engine/install/) started at boot. The containers may use up to 2.1 GB together.
2. Copy `docker-compose.prod.yml`, `.env.example`, and the folders `scripts/` and `deploy/` to one folder on the VM. Rename the second to `.env`, and replace `POSTGRES_PASSWORD` with a long random value. It goes into an address, so use letters and digits only (`openssl rand -hex 24`). Set `PUBLIC_URL` to the address of the app. Download `release.env` from the GitHub release you want to run. It holds `SPORTS_VERSION` and the digests of both images, which the release writes itself, and the file pins every image by digest. Tell Compose to read both files: `export COMPOSE_ENV_FILES=.env,release.env`.
3. The images are private. Sign in once with a GitHub token that only has `read:packages`: `docker login ghcr.io -u <github user>`.
4. Start it, and wait until every container is healthy:

   ```bash
   docker compose -f docker-compose.prod.yml up -d --wait
   ```

To upgrade, make a backup, copy `docker-compose.prod.yml`, `scripts/`, and `deploy/` of the new release over the old ones, do the same with its `release.env`, and run step 4 again. The `migrate` container updates the database first.

From 1.x to 2.0.0: `API_KEY` is gone. Rename `LLM_*` to `LLM_DEFAULT_*` and `LLM_ANALYSIS_*` to `LLM_REGULAMENTO_*` in `.env`, because the old names are no longer read, and add `PUBLIC_URL`. Give every program a token, and subscribe the calendars again. The catalog, the page cache, and `SETTINGS_KEY` stay.

### Open it to people

The app is reached through a [Cloudflare tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/), and [Authelia](https://www.authelia.com/) signs people in on the same machine. Cloudflare ends the HTTPS connection, so it can read the traffic, passwords included. Choose both host names once: logins and second factors belong to them.

1. In the Cloudflare dashboard, create a tunnel with two public host names: the app, such as `races.example.org`, goes to `http://web:8080`, and the login, such as `auth.example.org`, goes to `http://authelia:9091`. In the network of the tunnel, that name is the web container too: it gives the login page the name and the look of the app, and it passes on the real address of the visitor, which Authelia would otherwise take from the visitor. Write the token of the tunnel to `secrets/tunnel_token` (folder mode 700, file mode 644). Then add a [rate limiting rule](https://developers.cloudflare.com/waf/rate-limiting-rules/) for the password, the code, and a forgotten password: block an address after 10 requests in 10 seconds. Each password check takes 19 MB, and the login server has memory for twelve at once. The free plan has one rule for the whole domain, and it can match the path but not the host. So when Skadi uses the same domain, its paths belong in the same rule, as the last two here: `(http.request.uri.path in {"/api/firstfactor" "/api/secondfactor/totp" "/api/reset-password/identity/start" "/api/v1/auth/login" "/api/v1/auth/login/code"})`.
2. Run `sh scripts/login-setup.sh` once. It makes the folder `auth/` and prints a line. Put that line in `.env`, with `COMPOSE_PROFILES=internet`, `PUBLIC_URL=https://races.example.org`, `AUTH_HOST=auth.example.org`, and the values of your mail server. Without a mail server, the login writes its mails to `auth/mail.txt`, and you pass them on.
3. When your user on the machine does not have the id 1000, add `AUTH_UID` and `AUTH_GID` (`id -u` and `id -g`).
4. Add yourself as the first admin, and start the stack as above:

   ```bash
   sh scripts/login-user.sh add ana ana@example.org admin "Ana Silva"
   ```

5. Open the app, choose "Reset password?" at the login, and set a password with the link from the mail. An operator and an admin also have to add a second factor, and get no access before that. The login page shows a QR code, and next to it "QR Code (switch off to see the key)" for an app on the same device or without a camera. Then invite everybody else in `/admin`. The mails are in `deploy/login-mail/`, and the colours of the page in `web/public/login-theme/theme.css`.

To make a token without the app, such as for the first start: `docker compose -f docker-compose.prod.yml exec api python -m sports_api.tokens add skadi`.

To move to another server, make a backup, restore it there together with `.env`, `auth/`, and `secrets/`, stop the stack here, and start it there. The host names lead to the tunnel and not to an address, so nothing changes in the DNS. Never run the tunnel on two servers at once: Cloudflare would split the visitors between two databases.

### Manage people

An admin does this in `/admin`. The catalog itself holds no personal data. What this page needs is stored apart from it, as the last list says.

- **Invite:** enter a name, a short name for the login, an address, and a role. The person gets a mail, chooses a password behind its link, and signs in. The link works for 14 days and once. The page shows whether the mail server took the mail, whether it failed, and whether the invitation expired or was accepted. "Enviado" does not prove that somebody read the mail.
- **Change a role or remove a person:** both end the open sessions at once. Removing also deletes the calendar links of the person. Links from before version 2.7.0 of a person who has not signed in since stay in `/admin/acessos`. Nobody can change or remove the own account, and the last admin stays.
- **Help with a password:** an admin never sets or sees one. "Enviar ligação de acesso" mails a link that works for 1 hour, or for 14 days when the person has never signed in. "Bloquear a palavra-passe" is for an account in the wrong hands: the old password stops, all sessions end, and the person gets the link. After each change the person gets a mail that says so.
- **A lost phone:** speak to the person first, then choose "Repor segundo fator". It removes the app and the passkeys, ends the open sessions, and sends the person a mail. The page asks for a sign-in that is at most 10 minutes old, with password and code, so a stolen session of an admin cannot remove the protection of others. When an admin loses the own phone, another admin helps, or `sh scripts/login-user.sh reset-factor ana` on the machine.
- **Removing a person** also removes the second factor. When the page says that this failed, run `reset-factor` on the machine before the same short name is used again.

`scripts/login-user.sh` also adds, changes, lists, and removes people without the page. Its `remove` leaves the second factor, so run `reset-factor` too. After a change with the script, an open session of the app lasts up to 24 hours. To end it now, run `docker compose -f docker-compose.prod.yml exec api python -m sports_api.tokens sign-out`, which signs out everybody.

The service `people` makes the changes. It is the only one that writes `auth/users.json`, it sees no other file of `auth/`, and only the API reaches it. It sends the mails with the same mail server as the login. When the API has no `PEOPLE_URL`, because another OpenID Connect provider signs people in, the page says that people are managed there.

The page of the login server that manages the second factor needs a login session, and only its own address has one. So `/conta` in the app links to `https://<login address>/seguranca`, a page of this app. There each person sets up an app for codes with a QR code or a typed key, moves to a new phone, and adds or removes passkeys. Before a change, Authelia sends a code by mail. It accepts one code of the app per 30 seconds, and three mailed codes in 10 minutes. The service `factor-reset` removes a factor for an admin. It has no network, and it runs only the commands of the login server.

What is stored about people:

| Where | What | Until |
|---|---|---|
| `auth/users.json` | short name, name, address, role, and a hash of the password | the person is removed |
| table `account_links` | the same facts of an open invitation, and only a hash of its link | the address goes when the invitation is accepted, and the row 30 days after its end |
| table `known_people` | short name, the subject of the login, and the day of the last sign-in | the person is removed |

### Upgrade

1. Make a backup with `sh scripts/backup.sh backups`.
2. Fetch the files of the release, and put its `release.env` next to `.env`.
3. Run `docker compose -f docker-compose.prod.yml pull` and `docker compose -f docker-compose.prod.yml up -d --wait`.
4. Run `docker compose -f docker-compose.prod.yml restart authelia` when `deploy/authelia.yml` or `deploy/login-mail/` changed. The login server reads them only at its start.

**To 2.9.0:** fetch `deploy/` too, because `deploy/factor-reset.sh` is new, and restart Authelia, because `deploy/authelia.yml` changed. From now on Authelia also asks for the second factor before somebody changes it, when there is one. An admin with an open session signs in once more before the first "Repor segundo fator".

**To 2.8.0:** restart Authelia, because `deploy/authelia.yml` changed. Every mail now needs a mail server with TLS 1.3. To test yours: `openssl s_client -connect HOST:465 -tls1_3 </dev/null`. For port 587, add `-starttls smtp`.

**To 2.7.0:** an operator no longer sees the models, the tokens, and the people, so name an admin: `sh scripts/login-user.sh role ana admin`. Then end every session once with `docker compose -f docker-compose.prod.yml exec api python -m sports_api.tokens sign-out`. The page cannot end a session from before the upgrade when a person is removed. "Nunca entrou" means not since this version. To go back to 2.6.0, set that person to `operator` first, because the old version does not know the group `sports-admins`, and restore the backup.

### On a machine in a separate network (DMZ)

The stack also fits a small virtual machine, such as one in the DMZ of a Proxmox server. The tunnel opens its connections from the inside, so the firewall of that network needs no open port and no forwarded one.

- **In:** nothing. The web port listens on `127.0.0.1` of the machine only. Allow SSH from your own network.
- **Out:** DNS, HTTPS (443) to the calendars and the model, port 7844 (TCP and UDP) to Cloudflare for the tunnel, and the port of your mail server. Refuse everything that leads to your home network.
- **Users:** no container runs as root, and none can gain rights. The file system of each one is read-only.
- **Write access** is needed only here, so mount everything else read-only:

  | Path | Who writes | What |
  |---|---|---|
  | volume `sports_pg` | user 70 | the database |
  | volume `sports_cache` | user 10001 | downloaded pages and the heartbeat of the worker |
  | folder `auth/` | `AUTH_UID` | sessions and second factors of the login. The service `people` writes only `users.json`, and `factor-reset` only the database of the login |
  | volume `factor_resets` | `AUTH_UID` | memory only: the short name of a person whose second factor goes |
  | folder `backups/` | your user | the output of `scripts/backup.sh` |
  | `/tmp` in each container, `/var/run/postgresql` | the container | memory only, empty after a restart |

### Keep the containers away from the machine

A container with internet access can also reach the SSH port of the machine, and at a cloud provider the metadata service, which can hand out keys. `deploy/container-firewall.sh` closes both for every container of the machine, and leaves DNS open. Docker does not start without these rules. As root:

```bash
install -m 755 deploy/container-firewall.sh /usr/local/sbin/container-firewall
install -m 644 deploy/container-firewall.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now container-firewall
```

### Restart after an update

Ubuntu installs security updates every day by itself, but a new kernel works only after a restart. `deploy/weekly-restart.timer` restarts the machine on Sunday at 04:00 UTC when an update asks for it, and does nothing otherwise. The containers start again by themselves, and the pages are away for about a minute. As root:

```bash
install -m 644 deploy/weekly-restart.service deploy/weekly-restart.timer /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now weekly-restart.timer
```

### Learn about an attack

The API logs a refused login, a refused token, and a blocked client. A line has the name of the limit and never an address. The login server logs a wrong password with the name and the address, and Docker keeps at most 30 MB of it. Every hour, `scripts/watch-refusals.sh` counts these lines and sends the number, and nothing else, to a monitoring service.

1. Create a check in a service that writes to you when an hourly call does not come, or when the address with `/fail` at the end is called, such as Healthchecks.io.
2. Copy `.env.watch.example` to `.env.watch` (mode 600) and fill it in. Run `sh scripts/watch-refusals.sh` once.
3. Copy the two `sports-watch` files of `deploy/` to `~/.config/systemd/user/`, then run `systemctl --user enable --now sports-watch.timer`.

### Backup and restore

`scripts/backup.sh` and `scripts/restore.sh` are the runbook, and two checks keep them honest: `scripts/check-backup.sh` checks that both name the same stores and cover every volume of the Compose files, and `scripts/restore-check.sh` restores a backup of the seeded stack into an empty one and compares the rows of every table. Their comments say what each one does. The catalog (`sports_pg`) is backed up as a logical dump. `sports_cache` holds downloaded pages and the worker heartbeat and is not backed up, because the worker fetches the pages again. At most one day of the catalog may be lost (RPO 24 hours), and a restore on a new machine may take 4 hours (RTO); the restore itself takes a few minutes.

```bash
sh scripts/backup.sh backups
# Restore: stop the writers, restore, and start again. --force replaces a database that holds rows.
docker compose -f docker-compose.prod.yml stop web worker api
sh scripts/restore.sh --force backups/sports-<time>.dump
docker compose -f docker-compose.prod.yml up -d --wait
```

A restore must not disable triggers. The change feed relies on the triggers of the schema, and a restore with triggers off keeps the provisional feed values that the triggers would have replaced. `restore.sh` never passes `--disable-triggers`, and the check fails if a script does.

#### Off-site copy

`scripts/backup-offsite.sh` makes a backup, encrypts it together with `.env` and the folder `auth/`, and stores it in a bucket with the S3 API. The VM can encrypt but not decrypt, and it cannot change a stored copy.

1. Create a private bucket. Lock its objects for 30 days, and delete them after 35. Create a key for this bucket alone.
2. On your own computer, create a key pair, and copy only the public half to `secrets/backup-public.asc` on the VM. Without the private half no backup opens, so keep it and its passphrase in two places.

   ```bash
   gpg --quick-generate-key "sports backup" default default never
   gpg --armor --export "sports backup" > backup-public.asc
   ```

3. Create a check in a service that writes to you when a daily call does not come, such as Healthchecks.io.
4. Copy `.env.backup.example` to `.env.backup` (mode 600) and fill it in. Run `sh scripts/backup-offsite.sh` once.
5. Copy the two `sports-backup` files of `deploy/` to `~/.config/systemd/user/`, then run `systemctl --user enable --now sports-backup.timer` and `sudo loginctl enable-linger "$USER"`.

To restore, download a copy to your own computer, open it with `gpg --decrypt sports-<time>.tar.gpg | tar -xf -`, and send the dump and `env` to the machine. Do it once after the first start and then every three months, and write down the date.

### Let another service on the machine read the calendar

A Compose stack that joins the network `sports_catalog` reaches the API at `http://sports-api:8000`, with a token for programs. The network leads nowhere else.

## License

Copyright (C) 2026 Nuno Monteiro (MidgardApps)

This program is free software: you can redistribute it and/or modify it under the terms of the GNU Affero General Public License as published by the Free Software Foundation, version 3 of the License.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the [GNU Affero General Public License](LICENSE) for more details.

Whoever runs a changed version for other people must offer them its source code (section 13). The link at the bottom of every page does that. Change it in `web/src/source.ts` when you run your own version.

Versions up to 2.1.0 were published under GPL-3.0-only and keep that licence. The data and the photos have licences of their own, which `REUSE.toml` lists.

SPDX-License-Identifier: AGPL-3.0-only
