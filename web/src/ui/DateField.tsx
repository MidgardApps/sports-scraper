import { useState } from "react";

import { withYearOf, yearsAround } from "../dateParts.ts";
import { DatePartsField } from "./DatePartsField.tsx";

const YEARS = yearsAround(-1, 4);
const WHOLE_DAY = 10;

/**
 * A whole date in the order year, month, day. The value is "" or "YYYY-MM-DD". A date that is not
 * complete stays here, so nobody stores half of one.
 */
export function DateField({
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
  const pick = (next: string) => {
    const isWhole = next.length === WHOLE_DAY;
    setDraft(isWhole || !next ? null : next);
    if (isWhole) {
      onChange(next);
    } else if (!required) {
      onChange("");
    }
  };
  return (
    <DatePartsField
      testId={testId}
      label={label}
      value={draft ?? value}
      years={withYearOf(YEARS, value)}
      onChange={pick}
      withDay
      required={required}
    />
  );
}
