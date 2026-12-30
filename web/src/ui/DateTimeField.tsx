import { t } from "../i18n/catalog.ts";
import { DateField } from "./DateField.tsx";
import { FIELD, FIELD_LABEL } from "./styles.ts";

/**
 * A date in the order year, month, day, and its time. The value is "" or "YYYY-MM-DDTHH:MM", also
 * with seconds.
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
