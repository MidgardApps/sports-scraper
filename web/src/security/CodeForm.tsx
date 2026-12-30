import { useState, type ReactNode } from "react";

import { t, type MessageKey } from "../i18n/catalog.ts";
import { FIELD, FIELD_LABEL, MAIN_BUTTON, QUIET_BUTTON } from "../ui/styles.ts";
import { useWork } from "./useWork.ts";

interface Props {
  testId: string;
  label: MessageKey;
  send: MessageKey;
  /** The code of an app has digits only, and a phone then shows the right keyboard. */
  isDigits?: boolean;
  onSend: (code: string) => Promise<void>;
  onCancel: () => void;
  /** More buttons of the same step. */
  children?: ReactNode;
}

/** One code to type, from the app or from a mail. Spaces do not count. */
export function CodeForm(props: Props) {
  const { testId, label, send, isDigits = false, onSend, onCancel, children } = props;
  const [code, setCode] = useState("");
  const { busy, problem, run } = useWork("codeWrong");
  const clean = code.replace(/\s/g, "").toUpperCase();
  return (
    <form
      data-testid={testId}
      onSubmit={(event) => {
        event.preventDefault();
        void run(() => onSend(clean));
      }}
      className="space-y-3"
    >
      <label className={`${FIELD_LABEL} max-w-60`}>
        {t(label)}
        <input
          required
          autoFocus
          data-testid={`${testId}-code`}
          autoComplete="one-time-code"
          autoCapitalize="characters"
          inputMode={isDigits ? "numeric" : "text"}
          spellCheck={false}
          value={code}
          onChange={(event) => setCode(event.target.value)}
          className={`${FIELD} font-mono tracking-widest`}
        />
      </label>
      {problem ? (
        <p data-testid={`${testId}-problem`} role="alert" className="text-sm text-danger-ink">
          {problem}
        </p>
      ) : null}
      <div className="flex flex-wrap gap-2">
        <button
          type="submit"
          data-testid={`${testId}-send`}
          disabled={busy}
          className={MAIN_BUTTON}
        >
          {t(send)}
        </button>
        {children}
        <button
          type="button"
          data-testid={`${testId}-cancel`}
          onClick={onCancel}
          className={QUIET_BUTTON}
        >
          {t("securityCancel")}
        </button>
      </div>
    </form>
  );
}
