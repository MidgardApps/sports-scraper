import { useState } from "react";

import { withYearOf, yearsAround } from "../dateParts.ts";
import { t } from "../i18n/catalog.ts";
import { DatePartsField } from "./DatePartsField.tsx";
import { FIELD, FIELD_LABEL } from "./styles.ts";

const YEARS = yearsAround(-1, 4);
const WHOLE_DAY = 10;

/**
 * A date in the order year, month, day, and its time. The value is "" or "YYYY-MM-DDTHH:MM", also
 * with seconds. A date that is not complete stays here, so nobody stores half of one.
 */
export function DateTimeField({
  testId,
  label,
  value,
  onChange,
  required = false,
}: {
  testId: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  required?: boolean;
}) {
  const [draft, setDraft] = useState<string | null>(null);
  const [day = "", time = ""] = value.split("T");
  const pick = (next: string) => {
    const isWhole = next.length === WHOLE_DAY;
    setDraft(isWhole || !next ? null : next);
    if (isWhole) {
      onChange(`${next}T${time || "00:00"}`);
    } else if (!required) {
      onChange("");
    }
  };
  return (
    <div className="flex flex-wrap items-end gap-2 sm:col-span-2">
      <div className="min-w-64 flex-[3]">
        <DatePartsField
          testId={testId}
          label={label}
          value={draft ?? day}
          years={withYearOf(YEARS, day)}
          onChange={pick}
          withDay
          required={required}
        />
      </div>
      <label className={`${FIELD_LABEL} min-w-28 flex-1`}>
        {t("hour")}
        <input
          type="time"
          step="1"
          aria-label={`${label}: ${t("hour")}`}
          data-testid={`${testId}-time`}
          disabled={!day}
          required={required}
          value={time}
          onChange={(event) => {
            if (event.target.value) {
              onChange(`${day}T${event.target.value}`);
            }
          }}
          className={`${FIELD} disabled:opacity-60`}
        />
      </label>
    </div>
  );
}
