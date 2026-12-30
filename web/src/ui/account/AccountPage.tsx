import { useQuery } from "@tanstack/react-query";
import { LogOut, ShieldCheck } from "lucide-react";
import { useState } from "react";

import type { Api, Person } from "../../api/client.ts";
import { t } from "../../i18n/catalog.ts";
import { endSession } from "../../session.ts";
import { roleOf, usePerson } from "../person.ts";
import { ErrorPanel, LoadingPanel, PageTitle } from "../States.tsx";
import { PANEL, QUIET_BUTTON } from "../styles.ts";
import { TokenList } from "../TokenList.tsx";
import { CALENDAR_LINKS } from "./calendarLinks.ts";

/** Who is signed in, the way out, and the calendar links of this person. */
export function AccountPage({ api }: { api: Api }) {
  const person = usePerson();
  const links = useQuery({ queryKey: CALENDAR_LINKS, queryFn: api.calendarLinks });
  return (
    <main data-testid="account-page" className="mx-auto max-w-3xl space-y-6 px-4 py-6">
      <PageTitle name={t("account")} />
      <h1 className="text-2xl font-bold text-ink">{t("account")}</h1>
      <section className={`${PANEL} space-y-3 p-5`}>
        <p data-testid="account-name" className="text-sm text-soft">
          <span className="font-semibold break-words text-ink">{person.name}</span>
          {` · ${t(roleOf(person))}`}
        </p>
        <SignOut api={api} />
      </section>
      {person.security_url ? <SecondFactor person={person} /> : null}
      <section className={`${PANEL} space-y-3 p-5`}>
        <h2 className="text-base font-semibold text-ink">{t("calendarLinks")}</h2>
        <p className="text-sm text-soft">{t("calendarLinksHelp")}</p>
        {links.isLoading ? <LoadingPanel testId="links-loading" rows={1} /> : null}
        {links.isError ? (
          <ErrorPanel
            testId="links-error"
            text={t("calendarLinksError")}
            onRetry={() => {
              void links.refetch();
            }}
          />
        ) : null}
        {links.data ? (
          <TokenList
            testId="calendar-links"
            tokens={links.data}
            empty={t("calendarLinksNone")}
            onDelete={async (id) => {
              await api.deleteCalendarLink(id);
              await links.refetch();
            }}
          />
        ) : null}
      </section>
    </main>
  );
}

/** The login server holds the second factor, so its own page changes it. */
function SecondFactor({ person }: { person: Person }) {
  return (
    <section data-testid="account-factor" className={`${PANEL} space-y-3 p-5`}>
      <h2 className="text-base font-semibold text-ink">{t("factorTitle")}</h2>
      <p className="text-sm text-soft">
        {t(person.is_operator ? "factorNeeded" : "factorOptional")}
      </p>
      <a data-testid="factor-open" href={person.security_url} className={QUIET_BUTTON}>
        <ShieldCheck aria-hidden="true" className="size-4" />
        {t("factorOpen")}
      </a>
      <p className="text-sm text-soft">{t("factorPlace")}</p>
    </section>
  );
}

function SignOut({ api }: { api: Api }) {
  const [failed, setFailed] = useState(false);

  async function leave() {
    try {
      await api.logout();
      endSession();
    } catch {
      setFailed(true);
    }
  }

  return (
    <>
      <button
        type="button"
        data-testid="sign-out"
        onClick={() => {
          void leave();
        }}
        className={QUIET_BUTTON}
      >
        <LogOut aria-hidden="true" className="size-4" />
        {t("signOut")}
      </button>
      {failed ? (
        <p data-testid="sign-out-failed" role="alert" className="text-sm text-danger-ink">
          {t("signOutFailed")}
        </p>
      ) : null}
    </>
  );
}
