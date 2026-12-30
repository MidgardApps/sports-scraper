import { useState } from "react";

import { t, type MessageKey } from "../i18n/catalog.ts";
import { LoginProblem } from "./login.ts";

/** Say what went wrong. `refused` is what a refusal means for this form. */
function problemOf(error: unknown, refused: MessageKey): MessageKey {
  if (error instanceof LoginProblem) {
    const known: Record<number, MessageKey> = {
      401: refused,
      403: refused,
      409: "passkeyNameTaken",
      // The login server counts for ten minutes, and takes three codes of a mail in that time.
      429: "securityTooMany",
    };
    return known[error.status] ?? "securityFailed";
  }
  // The browser throws this when the person closes its window for passkeys.
  const isClosed = error instanceof Error && error.name === "NotAllowedError";
  return isClosed ? "passkeyStopped" : "securityFailed";
}

/** Run one request at a time, and keep the text of a problem. */
export function useWork(refused: MessageKey = "securityFailed") {
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState("");
  const run = async (work: () => Promise<void>) => {
    setBusy(true);
    setProblem("");
    try {
      await work();
    } catch (error) {
      setProblem(t(problemOf(error, refused)));
    }
    setBusy(false);
  };
  return { busy, problem, run };
}
