import { useState } from "react";

import { t } from "../../i18n/catalog.ts";
import { SecretBox } from "../SecretBox.tsx";
import { ErrorPanel, LoadingPanel } from "../States.tsx";
import { FIELD, MAIN_BUTTON, PANEL } from "../styles.ts";
import { TokenList } from "../TokenList.tsx";
import { useTokens, type OperatorProps } from "./queries.ts";

/** Which programs and calendar apps can read the catalog without a login. */
export function AccessTab({ api }: OperatorProps) {
  const tokens = useTokens({ api });
  const [name, setName] = useState("");
  const [isOperator, setIsOperator] = useState(false);
  const [secret, setSecret] = useState("");
  const [failed, setFailed] = useState(false);

  async function add() {
    try {
      const made = await api.addToken(name, isOperator);
      setSecret(made.secret);
      setName("");
      setIsOperator(false);
      setFailed(false);
      await tokens.refetch();
    } catch {
      setFailed(true);
    }
  }

  return (
    <div data-testid="ops-access" className="space-y-6">
      <section className={`${PANEL} space-y-3 p-5`}>
        <h2 className="text-base font-semibold text-ink">{t("tokenNew")}</h2>
        <p className="text-sm text-soft">{t("tokenHelp")}</p>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            void add();
          }}
          className="flex flex-wrap items-end gap-3"
        >
          <label className="flex min-w-48 flex-1 flex-col gap-1 text-xs font-medium text-ink">
            {t("tokenName")}
            <input
              required
              maxLength={80}
              data-testid="token-name"
              autoComplete="off"
              value={name}
              onChange={(event) => setName(event.target.value)}
              className={FIELD}
            />
          </label>
          <label className="inline-flex min-h-11 items-center gap-2 text-sm text-ink">
            <input
              type="checkbox"
              data-testid="token-operator"
              checked={isOperator}
              onChange={(event) => setIsOperator(event.target.checked)}
              className="size-4 accent-accent"
            />
            {t("tokenOperator")}
          </label>
          <button type="submit" data-testid="token-add" className={MAIN_BUTTON}>
            {t("tokenAdd")}
          </button>
        </form>
        {failed ? (
          <p data-testid="token-failed" role="alert" className="text-sm text-danger-ink">
            {t("tokenFailed")}
          </p>
        ) : null}
        {secret ? <SecretBox label={t("tokenSecret")} value={secret} /> : null}
      </section>
      <section className={`${PANEL} space-y-3 p-5`}>
        <h2 className="text-base font-semibold text-ink">{t("tokens")}</h2>
        {tokens.isLoading ? <LoadingPanel testId="tokens-loading" rows={1} /> : null}
        {tokens.isError ? (
          <ErrorPanel
            testId="tokens-error"
            text={t("tokensError")}
            onRetry={() => {
              void tokens.refetch();
            }}
          />
        ) : null}
        {tokens.data ? (
          <TokenList
            testId="ops-tokens"
            tokens={tokens.data}
            empty={t("tokensNone")}
            detailed
            onDelete={async (id) => {
              await api.deleteToken(id);
              await tokens.refetch();
            }}
          />
        ) : null}
      </section>
    </div>
  );
}
