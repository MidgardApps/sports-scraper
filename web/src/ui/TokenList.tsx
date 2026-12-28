import { useState } from "react";

import type { Token } from "../api/client.ts";
import { formatDate } from "../format.ts";
import { t } from "../i18n/catalog.ts";
import { QUIET_BUTTON } from "./styles.ts";

interface Props {
  testId: string;
  tokens: readonly Token[];
  empty: string;
  /** Say what each one is and who made it. */
  detailed?: boolean;
  onDelete: (id: string) => Promise<void>;
}

/** Tokens and calendar links. A deleted one stops working at once, so the button asks twice. */
export function TokenList({ testId, tokens, empty, detailed = false, onDelete }: Props) {
  const [chosen, setChosen] = useState("");
  const [problem, setProblem] = useState("");

  async function remove(id: string) {
    if (chosen !== id) {
      setChosen(id);
      return;
    }
    setChosen("");
    try {
      await onDelete(id);
      setProblem("");
    } catch {
      setProblem(t("tokenDeleteFailed"));
    }
  }

  return (
    <>
      {problem ? (
        <p data-testid={`${testId}-problem`} role="alert" className="text-sm text-danger-ink">
          {problem}
        </p>
      ) : null}
      {tokens.length === 0 ? <p className="text-sm text-soft">{empty}</p> : null}
      <ul data-testid={testId} className="space-y-2 text-sm text-soft">
        {tokens.map((token) => (
          <li
            key={token.id}
            className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-muted px-3 py-2"
          >
            <span className="min-w-0">
              <span className="font-medium break-words text-ink">{token.name}</span>
              {detailed ? ` · ${about(token)}` : ""}
              {` · ${usage(token)}`}
            </span>
            <button
              type="button"
              data-testid={`delete-${token.id}`}
              aria-label={`${t(chosen === token.id ? "tokenDeleteConfirm" : "tokenDelete")}: ${token.name}`}
              onClick={() => {
                void remove(token.id);
              }}
              className={QUIET_BUTTON}
            >
              {t(chosen === token.id ? "tokenDeleteConfirm" : "tokenDelete")}
            </button>
          </li>
        ))}
      </ul>
    </>
  );
}

function about(token: Token): string {
  const kind = token.kind === "calendar" ? t("tokenCalendar") : t("tokenProgram");
  const role = token.is_operator ? t("operator") : t("reader");
  return [kind, role, token.owner_name].filter(Boolean).join(" · ");
}

function usage(token: Token): string {
  return token.last_used_on
    ? `${t("tokenUsed")} ${formatDate(token.last_used_on)}`
    : t("tokenUnused");
}
