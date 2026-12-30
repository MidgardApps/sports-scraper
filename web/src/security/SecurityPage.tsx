import { ArrowLeft } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { t, type MessageKey } from "../i18n/catalog.ts";
import { ErrorPanel, LoadingPanel, PageTitle } from "../ui/States.tsx";
import { QUIET_BUTTON } from "../ui/styles.ts";
import { AppSetup } from "./AppSetup.tsx";
import { AppPanel, PasskeyPanel } from "./Factors.tsx";
import { Gate, Problem } from "./Gate.tsx";
import type { AppKey, Barrier, Login, Security } from "./login.ts";
import { useWork } from "./useWork.ts";

interface Props {
  login: Login;
  /** Leave for another page of the login server. */
  goTo: (address: string) => void;
}

/** The second factor of the person who is signed in at the login server. */
export function SecurityPage({ login, goTo }: Props) {
  const [security, setSecurity] = useState<Security | null>(null);
  const [failed, setFailed] = useState(false);

  const load = useCallback(async () => {
    setFailed(false);
    try {
      const found = await login.read();
      if (found) {
        setSecurity(found);
      } else {
        goTo(`/?${new URLSearchParams({ rd: window.location.href }).toString()}`);
      }
    } catch {
      setFailed(true);
    }
  }, [login, goTo]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <main data-testid="security-page" className="mx-auto max-w-3xl space-y-6 px-4 py-6">
      <PageTitle name={t("securityTitle")} />
      <a data-testid="security-back" href="/app" className={QUIET_BUTTON}>
        <ArrowLeft aria-hidden="true" className="size-4" />
        {t("securityBack")}
      </a>
      <h1 className="text-2xl font-bold text-ink">{t("securityTitle")}</h1>
      {failed ? (
        <ErrorPanel
          testId="security-error"
          text={t("securityError")}
          onRetry={() => {
            void load();
          }}
        />
      ) : null}
      {!failed && !security ? <LoadingPanel testId="security-loading" rows={2} /> : null}
      {security ? <Factors login={login} security={security} onChanged={load} /> : null}
    </main>
  );
}

/** A change that waits until the person has shown who they are. */
interface Goal {
  barrier: Exclude<Barrier, "none">;
  work: () => Promise<void>;
}

function Factors(props: { login: Login; security: Security; onChanged: () => Promise<void> }) {
  const { login, security, onChanged } = props;
  const [goal, setGoal] = useState<Goal | null>(null);
  const [made, setMade] = useState<AppKey | null>(null);
  const [done, setDone] = useState<MessageKey | null>(null);
  const { busy, problem, run } = useWork();

  /** Do the change, or ask first what the login server still wants. */
  async function advance(work: () => Promise<void>): Promise<void> {
    const barrier = await login.barrier();
    if (barrier === "mail") {
      await login.mailCode();
    }
    if (barrier !== "none") {
      setGoal({ barrier, work });
      return;
    }
    setGoal(null);
    // The panel of this page says what went wrong here, and not the form that has just gone.
    await run(work);
  }

  const start = (work: () => Promise<void>) => {
    setDone(null);
    void run(() => advance(work));
  };

  /** Make a change, and say that it is done. */
  const change = (work: () => Promise<void>, text: MessageKey) =>
    start(async () => {
      await work();
      await onChanged();
      setDone(text);
    });

  if (goal) {
    return (
      <Gate
        // A second barrier starts with an empty form.
        key={goal.barrier}
        login={login}
        security={security}
        barrier={goal.barrier}
        onPass={() => advance(goal.work)}
        onCancel={() => setGoal(null)}
      />
    );
  }
  if (made) {
    return (
      <AppSetup
        made={made}
        username={security.username}
        onSend={async (code) => {
          await login.finishApp(code);
          setMade(null);
          await onChanged();
          setDone("appSetUpDone");
        }}
        onCancel={() => {
          setMade(null);
          void run(login.cancelApp);
        }}
      />
    );
  }
  return (
    <>
      <p className="text-sm text-soft">
        {`${t("securityWho")} `}
        <span data-testid="security-username" className="font-semibold break-words text-ink">
          {security.username}
        </span>
        {`. ${t("securityHelp")}`}
      </p>
      <Problem text={problem} />
      {done ? (
        <p data-testid="security-done" role="status" className="text-sm font-medium text-ink">
          {t(done)}
        </p>
      ) : null}
      <AppPanel
        app={security.app}
        busy={busy}
        onSetUp={() => start(async () => setMade(await login.startApp()))}
        onRemove={() => change(login.removeApp, "appRemoved")}
      />
      <PasskeyPanel
        passkeys={security.passkeys}
        busy={busy}
        onAdd={(name) => change(() => login.addPasskey(name), "passkeyAdded")}
        onRemove={(one) => change(() => login.removePasskey(one.id), "passkeyRemoved")}
      />
    </>
  );
}
