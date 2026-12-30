import { ApiProblem } from "../../api/client.ts";
import { t } from "../../i18n/catalog.ts";

const TEXTS = {
  event_busy: "mergeBusy",
  duplicate_event: "problemDuplicate",
  duplicate_distance: "problemDistance",
  bad_phases: "problemPhases",
  bad_dates: "problemDates",
  bad_url: "problemUrl",
  pii_rejected: "problemPii",
  bad_pdf: "problemPdf",
  no_text: "problemNoText",
  no_document: "problemNoDocument",
  document_unavailable: "problemFetch",
  llm_budget: "problemBudget",
  llm_failed: "problemModel",
  analysis_off: "problemOff",
  model_off: "problemOff",
  key_needed: "problemKeyNeeded",
  settings_key_missing: "problemVault",
  person_exists: "problemPersonExists",
  address_in_use: "problemAddressInUse",
  invitation_open: "problemInvitationOpen",
  own_account: "problemOwnAccount",
  last_admin: "problemLastAdmin",
  no_person: "problemNoPerson",
  people_unavailable: "problemPeopleDown",
  people_elsewhere: "problemPeopleElsewhere",
  login_too_old: "problemLoginTooOld",
  factor_not_reset: "problemFactorStays",
  easy_to_guess: "problemEasyPassword",
  link_invalid: "linkInvalid",
  rate_limited: "problemTooMany",
} as const;

/** Say what went wrong in a way that tells the operator what to do. */
export function problemText(error: unknown): string {
  const code = error instanceof ApiProblem ? error.code : "";
  // The proxy refuses a large file with a page of its own, which has no code.
  if (error instanceof ApiProblem && error.status === 413) {
    return t("problemPdf");
  }
  return t(code in TEXTS ? TEXTS[code as keyof typeof TEXTS] : "problemOther");
}
