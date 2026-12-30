import { t } from "../i18n/catalog.ts";
import { DateField } from "./DateField.tsx";
import { FIELD, FIELD_LABEL } from "./styles.ts";

const count = (length: number) =>
  Array.from({ length }, (_unused, index) => String(index).padStart(2, "0"));
const HOURS = count(24);
const MINUTES = count(60);

/**
 * A date in the order year, month, day, and its time from 00:00 to 23:59. The field of the browser
 * would follow the language of the browser, and show 1 PM for 13:00. The value is "" or
 * "YYYY-MM-DDTHH:MM", also with seconds, which stay as they are.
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
  const [day = "", time = ""] = value.split("T");
  const [hour = "00", minute = "00", ...seconds] = (time || "00:00").split(":");
  const pick = (nextHour: string, nextMinute: string) =>
    onChange(`${day}T${[nextHour, nextMinute, ...seconds].join(":")}`);
  const parts = [
    ["hour", hour, HOURS, (next: string) => pick(next, minute)],
    ["minute", minute, MINUTES, (next: string) => pick(hour, next)],
  ] as const;
  return (
    <div className="flex flex-wrap items-end gap-2 sm:col-span-2">
      <div className="min-w-64 flex-[3]">
        <DateField
          testId={testId}
          label={label}
          value={day}
          onChange={(next) => onChange(next && `${next}T${time || "00:00"}`)}
          required={required}
        />
      </div>
      <div className="flex min-w-40 flex-1 gap-2">
        {parts.map(([part, chosen, choices, choose]) => (
          <label key={part} className={`${FIELD_LABEL} min-w-0 flex-1`}>
            {t(part)}
            <select
              aria-label={`${label}: ${t(part)}`}
              data-testid={`${testId}-${part}`}
              disabled={!day}
              required={required}
              value={day ? chosen : ""}
              onChange={(event) => choose(event.target.value)}
              className={`${FIELD} disabled:opacity-60`}
            >
              {day ? null : <option value="">{t("choose")}</option>}
              {choices.map((choice) => (
                <option key={choice} value={choice}>
                  {choice}
                </option>
              ))}
            </select>
          </label>
        ))}
      </div>
    </div>
  );
}
