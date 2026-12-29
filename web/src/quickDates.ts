/** Shortcuts for the dates people ask for most. */
import { addDays, firstDay, lisbonToday } from "./format.ts";
import { monthRange } from "./calendar/month.ts";
import type { Filters } from "./filters.ts";

type Dates = Pick<Filters, "weekend" | "dateFrom" | "dateTo">;

export const QUICK_DATES = ["weekend", "next30", "thisMonth"] as const;
type QuickDate = (typeof QUICK_DATES)[number];

const NO_DATES: Dates = { weekend: false, dateFrom: "", dateTo: "" };

/** The dates of a shortcut. They replace each other, because two of them rarely share a day. */
export function quickDates(code: QuickDate, today = lisbonToday()): Dates {
  if (code === "weekend") {
    return { ...NO_DATES, weekend: true };
  }
  const first = firstDay(today);
  if (code === "next30") {
    return { ...NO_DATES, dateFrom: first, dateTo: addDays(today, 30) };
  }
  const month = monthRange(today);
  return { ...NO_DATES, dateFrom: first < month.from ? month.from : first, dateTo: month.to };
}

export function isQuickDate(code: QuickDate, filters: Filters, today = lisbonToday()): boolean {
  const wanted = quickDates(code, today);
  return (
    filters.weekend === wanted.weekend &&
    filters.dateFrom === wanted.dateFrom &&
    filters.dateTo === wanted.dateTo
  );
}

/** Choose a shortcut, or clear it when it is already on. */
export function toggleQuickDate(code: QuickDate, filters: Filters, today = lisbonToday()): Dates {
  return isQuickDate(code, filters, today) ? NO_DATES : quickDates(code, today);
}
