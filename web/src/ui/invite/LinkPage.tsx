import { useQuery } from "@tanstack/react-query";
import { Eye, EyeOff, LogIn } from "lucide-react";
import { useState, type ReactNode } from "react";
import { useLocation } from "react-router";

import { ApiProblem, type AccountLink, type Api } from "../../api/client.ts";
import { t } from "../../i18n/catalog.ts";
import { loginHref } from "../../session.ts";
import { problemText } from "../edit/problems.ts";
import { SourceFooter } from "../layout/Footer.tsx";
import { ErrorPanel, LoadingPanel, PageTitle } from "../States.tsx";
import { FIELD, FIELD_LABEL, MAIN_BUTTON, PANEL, QUIET_BUTTON } from "../styles.ts";

interface Props {
  api: Api;
  baseUrl: string;
}

/**
 * The page that an invitation, or a mail for a new password, opens. The token is after the #, which a
 * browser sends to no server. Opening the page uses nothing up, because mail programs open links.
 */
export function LinkPage({ api, baseUrl }: Props) {
  const token = useLocation().hash.slice(1);
  const link = useQuery({
    queryKey: ["account-link", token],
    queryFn: () => api.accountLink(token),
    enabled: token !== "",
    staleTime: Infinity,
    refetchOnWindowFocus: false,
  });
  const isOver =
    token === "" || (link.error instanceof ApiProblem && link.error.code === "link_invalid");
  if (isOver) {
    return (
      <Frame title={t("linkPasswordTitle")}>
        <p data-testid="link-invalid" role="alert" className="text-sm text-danger-ink">
          {t("linkInvalid")}
        </p>
      </Frame>
    );
  }
  if (link.isError) {
    return (
      <Frame title={t("linkPasswordTitle")}>
        <ErrorPanel
          testId="link-error"
          text={`${t("linkError")} ${problemText(link.error)}`}
          onRetry={() => {
            void link.refetch();
          }}
        />
      </Frame>
    );
  }
  return link.data ? (
    <ChoosePassword api={api} baseUrl={baseUrl} token={token} link={link.data} />
  ) : (
    <Frame title={t("linkPasswordTitle")}>
      <LoadingPanel testId="link-loading" rows={1} />
    </Frame>
  );
}

function Frame({ title, children }: { title: string; children: ReactNode }) {
  return (
    <>
      <main className="mx-auto max-w-md px-4 py-16">
        <section data-testid="link-page" className={`${PANEL} space-y-4 p-6`}>
          <PageTitle name={title} />
          <img src="/icon.svg" alt="" width="48" height="48" className="mx-auto size-12" />
          <h1 className="text-center text-2xl font-bold text-ink">{title}</h1>
          {children}
        </section>
      </main>
      <SourceFooter />
    </>
  );
}

function ChoosePassword({
  api,
  baseUrl,
  token,
  link,
}: Props & { token: string; link: AccountLink }) {
  const [password, setPassword] = useState("");
  const [shown, setShown] = useState(false);
  const [status, setStatus] = useState<"open" | "saving" | "done">("open");
  const [problem, setProblem] = useState("");

  async function save() {
    setStatus("saving");
    setProblem("");
    try {
      await api.choosePassword(token, password);
      setStatus("done");
    } catch (error) {
      setProblem(problemText(error));
      setStatus("open");
    }
  }

  const title = t(link.kind === "invitation" ? "linkInviteTitle" : "linkPasswordTitle");
  if (status === "done") {
    return (
      <Frame title={title}>
        <p data-testid="link-done" role="status" className="text-sm text-ink">
          {t("linkDone")}
        </p>
        <a data-testid="link-login" href={loginHref(baseUrl, "/")} className={MAIN_BUTTON}>
          <LogIn aria-hidden="true" className="size-4" />
          {t("signIn")}
        </a>
      </Frame>
    );
  }
  const Icon = shown ? EyeOff : Eye;
  return (
    <Frame title={title}>
      <p className="text-sm text-soft">
        {`${t("linkHello")} ${link.name}! ${t("linkUsername")} `}
        <strong data-testid="link-username" className="break-words text-ink">
          {link.username}
        </strong>
        .
      </p>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          void save();
        }}
        className="space-y-3"
      >
        {/* A password manager stores the name with the password. */}
        <input readOnly hidden name="username" autoComplete="username" value={link.username} />
        <div className="flex items-end gap-2">
          <label className={`${FIELD_LABEL} flex-1`}>
            {t("linkPassword")}
            <input
              required
              type={shown ? "text" : "password"}
              name="password"
              minLength={12}
              maxLength={128}
              data-testid="link-password"
              autoComplete="new-password"
              aria-describedby="link-password-help"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className={FIELD}
            />
          </label>
          <button
            type="button"
            data-testid="link-show"
            onClick={() => setShown(!shown)}
            className={QUIET_BUTTON}
          >
            <Icon aria-hidden="true" className="size-4" />
            {t(shown ? "linkHide" : "linkShow")}
          </button>
        </div>
        <p id="link-password-help" className="text-xs text-soft">
          {t("linkPasswordHelp")}
        </p>
        {link.needs_second_factor ? (
          <p data-testid="link-factor" className="text-sm text-soft">
            {t("linkSecondFactor")}
          </p>
        ) : null}
        {problem ? (
          <p data-testid="link-problem" role="alert" className="text-sm text-danger-ink">
            {problem}
          </p>
        ) : null}
        <button
          type="submit"
          data-testid="link-save"
          disabled={status === "saving"}
          className={`${MAIN_BUTTON} w-full`}
        >
          {t("linkSave")}
        </button>
      </form>
    </Frame>
  );
}
