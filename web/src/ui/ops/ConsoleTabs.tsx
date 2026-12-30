import type { LucideIcon } from "lucide-react";
import { NavLink } from "react-router";

import { SCROLL_ROW } from "../styles.ts";

export interface ConsoleTab {
  /** The address of the tab, which is also the end of its test id. */
  to: string;
  id: string;
  label: string;
  icon: LucideIcon;
  waiting?: number;
}

/** The tabs of the console and of the administration. Each one has an address. */
export function ConsoleTabs({ name, tabs }: { name: string; tabs: readonly ConsoleTab[] }) {
  return (
    <nav aria-label={name} className={`${SCROLL_ROW} border-b border-line pb-2`}>
      {tabs.map(({ to, id, label, icon: Icon, waiting = 0 }) => (
        <NavLink
          key={id}
          to={to}
          end
          data-testid={`ops-tab-${id}`}
          className="inline-flex min-h-11 shrink-0 items-center gap-2 rounded-lg px-3 text-sm max-sm:px-2.5 font-medium text-soft hover:bg-strong hover:text-ink aria-[current=page]:bg-accent aria-[current=page]:text-on-accent"
        >
          <Icon aria-hidden="true" className="size-4 shrink-0" />
          {label}
          {waiting > 0 ? (
            <span
              data-testid="ops-waiting"
              className="rounded-full bg-accent-soft px-2 text-xs font-semibold text-link tabular-nums"
            >
              {waiting}
            </span>
          ) : null}
        </NavLink>
      ))}
    </nav>
  );
}
