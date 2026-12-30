import { useState } from "react";

import {
  ApiProblem,
  type Api,
  type Invitation,
  type Member,
  type RoleName,
} from "../../api/client.ts";
import { formatDate, formatInstant, formatInstantDay } from "../../format.ts";
import { t, type MessageKey } from "../../i18n/catalog.ts";
import { loginHref } from "../../session.ts";
import { ConfirmButton } from "../ConfirmButton.tsx";
import { problemText } from "../edit/problems.ts";
import { ErrorPanel, LoadingPanel } from "../States.tsx";
import { FIELD, FIELD_LABEL, MAIN_BUTTON, PANEL, QUIET_BUTTON } from "../styles.ts";
import { useInvitations, usePeople, type OperatorProps } from "./queries.ts";

const ROLES = ["reader", "operator", "admin"] as const;
const ROLE_HELP = ["roleReaderHelp", "roleOperatorHelp", "roleAdminHelp"] as const;

/** What the last action did. A problem interrupts a person who hears the page, and a success waits. */
interface Note {
  text: string;
  failed: boolean;
  /** The password was given too long ago for this action. */
  isStale?: boolean;
}

const good = (text: string): Note => ({ text, failed: false });
const bad = (text: string): Note => ({ text, failed: true });

function refusal(error: unknown): Note {
  const isStale = error instanceof ApiProblem && error.code === "login_too_old";
  return { ...bad(problemText(error)), isStale };
}

/** Run one action at a time, and say what came of it. */
function useAction() {
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<Note | null>(null);
  const run = async (action: () => Promise<Note | null>) => {
    setBusy(true);
    setNote(null);
    try {
      setNote(await action());
    } catch (error) {
      setNote(refusal(error));
    }
    setBusy(false);
  };
  return { busy, note, run };
}

function NoteLine({ testId, note }: { testId: string; note: Note | null }) {
  return note ? (
    <p
      data-testid={testId}
      role={note.failed ? "alert" : "status"}
      className={`text-sm ${note.failed ? "text-danger-ink" : "text-ink"}`}
    >
      {note.text}
    </p>
  ) : null;
}

/** Who can sign in, with which role, and who was invited. */
export function PeopleTab({ api, baseUrl }: OperatorProps & { baseUrl: string }) {
  const people = usePeople({ api });
  const invitations = useInvitations({ api });
  const reload = async () => {
    await Promise.all([people.refetch(), invitations.refetch()]);
  };
  return (
    <div data-testid="ops-people" className="space-y-6">
      <InviteForm api={api} onChanged={reload} />
      <section className={`${PANEL} space-y-3 p-5`}>
        <h2 className="text-base font-semibold text-ink">{t("invitations")}</h2>
        {invitations.isLoading ? <LoadingPanel testId="invitations-loading" rows={1} /> : null}
        {invitations.isError ? (
          <ErrorPanel
            testId="invitations-error"
            text={t("invitationsError")}
            onRetry={() => {
              void invitations.refetch();
            }}
          />
        ) : null}
        {invitations.data ? (
          <InvitationList api={api} rows={invitations.data} onChanged={reload} />
        ) : null}
      </section>
      <section className={`${PANEL} space-y-3 p-5`}>
        <h2 className="text-base font-semibold text-ink">{t("peopleTitle")}</h2>
        <p className="text-sm text-soft">{t("personLinkHelp")}</p>
        <p className="text-sm text-soft">{t("personLockHelp")}</p>
        <p className="text-sm text-soft">{t("personFactorHelp")}</p>
        {people.isLoading ? <LoadingPanel testId="people-loading" rows={1} /> : null}
        {people.isError ? (
          <ErrorPanel
            testId="people-error"
            text={`${t("peopleError")} ${problemText(people.error)}`}
            onRetry={() => {
              void people.refetch();
            }}
          />
        ) : null}
        {people.data ? (
          <PeopleList api={api} baseUrl={baseUrl} people={people.data} onChanged={reload} />
        ) : null}
      </section>
    </div>
  );
}

const EMPTY = { username: "", name: "", email: "", role: "reader" as RoleName };

function InviteForm({ api, onChanged }: { api: Api; onChanged: () => Promise<void> }) {
  const [form, setForm] = useState(EMPTY);
  const { busy, note, run } = useAction();
  const update = (change: Partial<typeof EMPTY>) => setForm((old) => ({ ...old, ...change }));

  async function send(): Promise<Note> {
    const made = await api.invite(form);
    setForm(EMPTY);
    await onChanged();
    return made.state === "sent" ? good(t("inviteSent")) : bad(t("inviteFailed"));
  }

  return (
    <section className={`${PANEL} space-y-3 p-5`}>
      <h2 className="text-base font-semibold text-ink">{t("inviteTitle")}</h2>
      <p className="text-sm text-soft">{t("inviteHelp")}</p>
      <form
        data-testid="invite-form"
        onSubmit={(event) => {
          event.preventDefault();
          void run(send);
        }}
        className="space-y-3"
      >
        <div className="grid gap-3 sm:grid-cols-2">
          <label className={FIELD_LABEL}>
            {t("inviteName")}
            <input
              required
              maxLength={100}
              data-testid="invite-name"
              autoComplete="off"
              value={form.name}
              onChange={(event) => update({ name: event.target.value })}
              className={FIELD}
            />
          </label>
          <label className={FIELD_LABEL}>
            {t("inviteEmail")}
            <input
              required
              type="email"
              maxLength={254}
              data-testid="invite-email"
              autoComplete="off"
              value={form.email}
              onChange={(event) => update({ email: event.target.value })}
              className={FIELD}
            />
          </label>
          <label className={FIELD_LABEL}>
            {t("inviteUsername")}
            <input
              required
              maxLength={32}
              pattern="[a-z0-9][a-z0-9._\-]*"
              title={t("inviteUsernameHelp")}
              data-testid="invite-username"
              autoComplete="off"
              autoCapitalize="none"
              spellCheck={false}
              value={form.username}
              onChange={(event) => update({ username: event.target.value.toLowerCase() })}
              className={FIELD}
            />
            <span className="font-normal">{t("inviteUsernameHelp")}</span>
          </label>
          <label className={FIELD_LABEL}>
            {t("personRole")}
            <RoleSelect
              testId="invite-role"
              value={form.role}
              onChange={(role) => update({ role })}
            />
          </label>
        </div>
        <ul className="list-disc space-y-1 pl-5 text-sm text-soft">
          {ROLE_HELP.map((key) => (
            <li key={key}>{t(key)}</li>
          ))}
        </ul>
        <button type="submit" data-testid="invite-send" disabled={busy} className={MAIN_BUTTON}>
          {t("inviteSend")}
        </button>
      </form>
      <NoteLine testId="invite-note" note={note} />
    </section>
  );
}

function RoleSelect(props: {
  testId: string;
  value: RoleName | "";
  onChange: (role: RoleName) => void;
}) {
  return (
    <select
      data-testid={props.testId}
      value={props.value}
      onChange={(event) => {
        const chosen = ROLES.find((role) => role === event.target.value);
        if (chosen) {
          props.onChange(chosen);
        }
      }}
      className={FIELD}
    >
      {props.value === "" ? <option value="">{t("personNoRole")}</option> : null}
      {ROLES.map((role) => (
        <option key={role} value={role}>
          {t(role)}
        </option>
      ))}
    </select>
  );
}

const STATES: Record<Invitation["state"], (row: Invitation) => string> = {
  sent: (row) => `${t("invitationSent")} ${formatInstantDay(row.expires_at)}`,
  failed: () => t("invitationFailed"),
  expired: (row) => `${t("invitationExpired")} ${formatInstantDay(row.expires_at)}`,
  accepted: (row) => `${t("invitationAccepted")} ${formatInstantDay(row.accepted_at)}`,
};

function InvitationList(props: {
  api: Api;
  rows: readonly Invitation[];
  onChanged: () => Promise<void>;
}) {
  const { api, rows, onChanged } = props;
  const { busy, note, run } = useAction();

  async function sendAgain(id: string): Promise<Note> {
    const made = await api.sendInvitation(id);
    await onChanged();
    return made.state === "sent" ? good(t("inviteSent")) : bad(t("personLinkFailed"));
  }

  async function cancel(id: string): Promise<null> {
    await api.cancelInvitation(id);
    await onChanged();
    return null;
  }

  return (
    <>
      <NoteLine testId="invitations-note" note={note} />
      {rows.length === 0 ? <p className="text-sm text-soft">{t("invitationsNone")}</p> : null}
      <ul data-testid="invitations" className="space-y-2 text-sm text-soft">
        {rows.map((row) => (
          <li
            key={row.id}
            data-testid={`invitation-${row.username}`}
            className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-muted px-3 py-2"
          >
            <div className="min-w-0">
              <p className="break-words">
                <span className="font-medium text-ink">{row.name}</span>
                {` · ${[row.username, row.email, t(row.role)].filter(Boolean).join(" · ")}`}
              </p>
              <p data-testid={`invitation-state-${row.username}`}>
                <span
                  className={
                    row.state === "failed" || row.state === "expired"
                      ? "font-medium text-danger-ink"
                      : "font-medium text-ink"
                  }
                >
                  {STATES[row.state](row)}
                </span>
                {` · ${t("invitationBy")} ${row.invited_by}`}
              </p>
            </div>
            {row.state === "accepted" ? null : (
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  data-testid={`invitation-again-${row.username}`}
                  aria-label={`${t("invitationAgain")}: ${row.name}`}
                  disabled={busy}
                  onClick={() => {
                    void run(() => sendAgain(row.id));
                  }}
                  className={QUIET_BUTTON}
                >
                  {t("invitationAgain")}
                </button>
                <ConfirmButton
                  testId={`invitation-cancel-${row.username}`}
                  label={row.state === "expired" ? "invitationDelete" : "invitationCancel"}
                  about={row.name}
                  disabled={busy}
                  onConfirm={() => {
                    void run(() => cancel(row.id));
                  }}
                />
              </div>
            )}
          </li>
        ))}
      </ul>
    </>
  );
}

function PeopleList(props: {
  api: Api;
  baseUrl: string;
  people: readonly Member[];
  onChanged: () => Promise<void>;
}) {
  const { api, baseUrl, people, onChanged } = props;
  const { busy, note, run } = useAction();

  async function act(work: () => Promise<Note>): Promise<Note> {
    const outcome = await work();
    await onChanged();
    return outcome;
  }

  const link = (person: Member, isLocked: boolean) => async () => {
    const sent = await api.sendPasswordLink(person.username, isLocked);
    const failure: MessageKey = isLocked ? "personLockedLinkFailed" : "personLinkFailed";
    return sent.is_sent
      ? good(`${person.name}: ${t("personLinkSent")} ${formatInstant(sent.expires_at)}.`)
      : bad(t(failure));
  };

  const resetFactor = (person: Member) => async () =>
    (await api.resetFactor(person.username))
      ? good(`${person.name}: ${t("personFactorDone")}`)
      : bad(`${person.name}: ${t("personFactorNotTold")}`);

  return (
    <>
      <NoteLine testId="people-note" note={note} />
      {note?.isStale ? (
        <a
          data-testid="sign-in-again"
          href={loginHref(baseUrl, "/admin", true)}
          className={MAIN_BUTTON}
        >
          {t("signInAgain")}
        </a>
      ) : null}
      <ul data-testid="people" className="space-y-2 text-sm text-soft">
        {people.map((person) => (
          <li
            key={person.username}
            data-testid={`person-${person.username}`}
            className="space-y-3 rounded-lg bg-muted px-3 py-3"
          >
            <PersonLine person={person} />
            {person.is_you ? null : (
              <div className="flex flex-wrap items-end gap-2">
                <RoleForm
                  // A role that somebody else changed starts the choice again.
                  key={person.role ?? ""}
                  person={person}
                  busy={busy}
                  onSave={(role) => {
                    void run(() =>
                      act(async () => {
                        await api.changeRole(person.username, role);
                        return good(`${person.name}: ${t("personRoleDone")}`);
                      }),
                    );
                  }}
                />
                <button
                  type="button"
                  data-testid={`person-link-${person.username}`}
                  aria-label={`${t("personLink")}: ${person.name}`}
                  disabled={busy}
                  onClick={() => {
                    void run(() => act(link(person, false)));
                  }}
                  className={QUIET_BUTTON}
                >
                  {t("personLink")}
                </button>
                {person.is_locked ? null : (
                  <ConfirmButton
                    testId={`person-lock-${person.username}`}
                    label="personLock"
                    about={person.name}
                    disabled={busy}
                    onConfirm={() => {
                      void run(() => act(link(person, true)));
                    }}
                  />
                )}
                <ConfirmButton
                  testId={`person-factor-${person.username}`}
                  label="personFactor"
                  about={person.name}
                  disabled={busy}
                  onConfirm={() => {
                    void run(() => act(resetFactor(person)));
                  }}
                />
                <ConfirmButton
                  testId={`person-remove-${person.username}`}
                  label="personRemove"
                  about={person.name}
                  disabled={busy}
                  onConfirm={() => {
                    void run(() =>
                      act(async () => {
                        await api.removePerson(person.username);
                        return good(`${person.name}: ${t("personRemoved")}`);
                      }),
                    );
                  }}
                />
              </div>
            )}
          </li>
        ))}
      </ul>
    </>
  );
}

function PersonLine({ person }: { person: Member }) {
  const login = person.last_login_on
    ? `${t("personLastLogin")} ${formatDate(person.last_login_on)}`
    : t("personNeverLogin");
  const about = [
    person.is_you ? t("personYou") : "",
    person.role ? t(person.role) : t("personNoRole"),
    login,
  ];
  return (
    <div className="min-w-0">
      <p className="break-words">
        <span className="font-medium text-ink">{person.name}</span>
        {` · ${[person.username, person.email].filter(Boolean).join(" · ")}`}
      </p>
      <p>
        {about.filter(Boolean).join(" · ")}
        {person.is_locked ? (
          <span className="font-medium text-danger-ink">{` · ${t("personLocked")}`}</span>
        ) : null}
      </p>
    </div>
  );
}

function RoleForm(props: { person: Member; busy: boolean; onSave: (role: RoleName) => void }) {
  const { person, busy, onSave } = props;
  const [role, setRole] = useState<RoleName | "">(person.role ?? "");
  const isNew = role !== "" && role !== person.role;
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        if (isNew) {
          onSave(role);
        }
      }}
      className="flex flex-wrap items-end gap-2"
    >
      <label className={`${FIELD_LABEL} min-w-40`}>
        {`${t("personRole")}: ${person.name}`}
        <RoleSelect testId={`person-role-${person.username}`} value={role} onChange={setRole} />
      </label>
      {isNew ? (
        <button
          type="submit"
          data-testid={`person-role-save-${person.username}`}
          disabled={busy}
          className={MAIN_BUTTON}
        >
          {t("personRoleSave")}
        </button>
      ) : null}
    </form>
  );
}
