import { useQueryClient } from "@tanstack/react-query";
import { CalendarPlus } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";

import { ApiProblem, type Api } from "../../api/client.ts";
import { subscribeHref, withCalendarKey } from "../../filters.ts";
import { t, type MessageKey } from "../../i18n/catalog.ts";
import { CALENDAR_LINKS } from "../account/calendarLinks.ts";
import { SecretBox } from "../SecretBox.tsx";
import { MAIN_BUTTON, PANEL } from "../styles.ts";

interface Props {
  api: Api;
  /** The address of the calendar, without a key. */
  feed: string;
  /** What the account page calls the link. */
  name: string;
}

/**
 * A calendar app has no login, so it gets an address with a key of its own.
 *
 * The parent gives this a new `key` when the filters change: the address belongs to them.
 */
export function SubscribeButton({ api, feed, name }: Props) {
  const [address, setAddress] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<MessageKey | null>(null);
  const queries = useQueryClient();

  async function make() {
    setBusy(true);
    try {
      const { secret } = await api.addCalendarLink(name);
      setAddress(withCalendarKey(feed, secret));
      setProblem(null);
      void queries.invalidateQueries({ queryKey: CALENDAR_LINKS });
    } catch (error) {
      const full = error instanceof ApiProblem && error.code === "too_many_links";
      setProblem(full ? "calendarLinksFull" : "calendarLinkFailed");
    }
    setBusy(false);
  }

  if (address) {
    return (
      <section data-testid="calendar-address" className={`${PANEL} w-full space-y-3 p-4`}>
        <SecretBox label={t("calendarAddress")} value={address} />
        <p className="text-sm text-soft">{t("calendarAddressHelp")}</p>
        <a data-testid="calendar-open" href={subscribeHref(address)} className={MAIN_BUTTON}>
          <CalendarPlus aria-hidden="true" className="size-4" />
          {t("calendarOpen")}
        </a>
      </section>
    );
  }
  return (
    <>
      <button
        type="button"
        data-testid="calendar-subscribe"
        disabled={busy}
        onClick={() => {
          void make();
        }}
        className={MAIN_BUTTON}
      >
        <CalendarPlus aria-hidden="true" className="size-4" />
        {t("subscribeDeadlines")}
      </button>
      {problem ? (
        <p data-testid="calendar-problem" role="alert" className="w-full text-sm text-danger-ink">
          {t(problem)}{" "}
          <Link to="/conta" className="text-link underline">
            {t("account")}
          </Link>
        </p>
      ) : null}
    </>
  );
}
