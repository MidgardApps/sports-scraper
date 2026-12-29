import { useState } from "react";

import { t, type MessageKey } from "../i18n/catalog.ts";
import { QUIET_BUTTON } from "./styles.ts";

interface Props {
  testId: string;
  label: MessageKey;
  /** What it acts on, for a person who hears the page. */
  about: string;
  disabled?: boolean;
  onConfirm: () => void;
}

/** A button for what cannot be undone. The first click asks, and leaving the button takes it back. */
export function ConfirmButton({ testId, label, about, disabled = false, onConfirm }: Props) {
  const [asked, setAsked] = useState(false);
  const text = asked ? `${t("confirmAgain")}: ${t(label)}` : t(label);
  return (
    <button
      type="button"
      data-testid={testId}
      aria-label={`${text}: ${about}`}
      disabled={disabled}
      onBlur={() => setAsked(false)}
      onClick={() => {
        setAsked(!asked);
        if (asked) {
          onConfirm();
        }
      }}
      className={`${QUIET_BUTTON} disabled:opacity-60 ${asked ? "border-danger-line bg-danger-soft text-danger-ink" : ""}`}
    >
      {text}
    </button>
  );
}
