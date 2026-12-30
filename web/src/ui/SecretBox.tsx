import { Check, Copy } from "lucide-react";
import { useState } from "react";

import { t } from "../i18n/catalog.ts";
import { FIELD, QUIET_BUTTON } from "./styles.ts";

/** A text that shows once. The field stays readable where the browser has no clipboard. */
export function SecretBox({ label, value }: { label: string; value: string }) {
  const [outcome, setOutcome] = useState<"" | "copied" | "failed">("");

  async function copy() {
    try {
      await navigator.clipboard.writeText(value);
      setOutcome("copied");
    } catch {
      setOutcome("failed");
    }
  }

  const Icon = outcome === "copied" ? Check : Copy;
  return (
    <div className="flex flex-wrap items-end gap-2">
      <label className="flex min-w-48 flex-1 flex-col gap-1 text-xs font-medium text-ink">
        {label}
        <input
          readOnly
          data-testid="secret"
          value={value}
          onFocus={(event) => event.target.select()}
          className={FIELD}
        />
      </label>
      <button
        type="button"
        data-testid="secret-copy"
        onClick={() => {
          void copy();
        }}
        className={QUIET_BUTTON}
      >
        <Icon aria-hidden="true" className="size-4" />
        <span aria-live="polite">{t(outcome === "copied" ? "copiedText" : "copy")}</span>
      </button>
      {outcome === "failed" ? (
        <p data-testid="secret-copy-failed" role="alert" className="w-full text-sm text-danger-ink">
          {t("copyFailed")}
        </p>
      ) : null}
    </div>
  );
}
