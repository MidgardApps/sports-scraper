import { useQuery, useQueryClient } from "@tanstack/react-query";
import { LogIn } from "lucide-react";
import { useEffect, type ReactNode } from "react";
import { useLocation } from "react-router";

import type { Api } from "../api/client.ts";
import { t } from "../i18n/catalog.ts";
import { loginHref, onSessionEnd, returnPath } from "../session.ts";
import { SourceFooter } from "./layout/Footer.tsx";
import { PersonContext } from "./person.ts";
import { ErrorPanel, LoadingPanel, PageTitle } from "./States.tsx";
import { MAIN_BUTTON, PANEL } from "./styles.ts";

const ME = ["me"];

interface Props {
  api: Api;
  baseUrl: string;
  children: ReactNode;
}

/** Nothing of the app shows before the API says who is there. */
export function LoginGate({ api, baseUrl, children }: Props) {
  const queries = useQueryClient();
  const me = useQuery({
    queryKey: ME,
    queryFn: api.me,
    staleTime: Infinity,
    refetchOnWindowFocus: false,
  });

  // What one person read must not wait in the cache for the next one.
  useEffect(
    () =>
      onSessionEnd(() => {
        queries.removeQueries({ predicate: (query) => query.queryKey[0] !== ME[0] });
        queries.setQueryData(ME, null);
      }),
    [queries],
  );

  if (me.data) {
    return <PersonContext value={me.data}>{children}</PersonContext>;
  }
  return (
    <>
      <main className="mx-auto max-w-md space-y-6 px-4 py-16">
        {me.isError ? (
          <ErrorPanel
            testId="login-error"
            text={t("errorLogin")}
            onRetry={() => {
              void me.refetch();
            }}
          />
        ) : null}
        {me.isLoading ? <LoadingPanel testId="login-loading" rows={1} /> : null}
        {me.data === null ? <LoginPanel baseUrl={baseUrl} /> : null}
      </main>
      <SourceFooter />
    </>
  );
}

const NOTES = { failed: "loginFailed", "no-access": "loginNoAccess" } as const;

function LoginPanel({ baseUrl }: { baseUrl: string }) {
  const { pathname, search } = useLocation();
  const outcome = new URLSearchParams(search).get("login");
  const note = outcome === "failed" || outcome === "no-access" ? NOTES[outcome] : null;
  return (
    <section data-testid="login-page" className={`${PANEL} space-y-4 p-6 text-center`}>
      <PageTitle name={t("signIn")} />
      <img src="/icon.svg" alt="" width="48" height="48" className="mx-auto size-12" />
      <h1 className="text-2xl font-bold text-ink">{t("title")}</h1>
      <p className="text-sm text-soft">{t("loginHelp")}</p>
      {note ? (
        <p data-testid="login-note" role="alert" className="text-sm text-danger-ink">
          {t(note)}
        </p>
      ) : null}
      <a
        data-testid="login"
        href={loginHref(baseUrl, returnPath(pathname, search))}
        className={MAIN_BUTTON}
      >
        <LogIn aria-hidden="true" className="size-4" />
        {t("signIn")}
      </a>
    </section>
  );
}
