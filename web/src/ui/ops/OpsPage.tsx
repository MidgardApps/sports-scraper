import { NavLink, useParams } from "react-router";

import type { Api } from "../../api/client.ts";
import { t } from "../../i18n/catalog.ts";
import { NotFound } from "../NotFound.tsx";
import { usePerson } from "../person.ts";
import { EmptyPanel, ErrorPanel, LoadingPanel, PageTitle } from "../States.tsx";
import { SCROLL_ROW } from "../styles.ts";
import { AccessTab } from "./AccessTab.tsx";
import { CrawlTab } from "./CrawlTab.tsx";
import { DecisionsTab } from "./DecisionsTab.tsx";
import { HealthPanel } from "./HealthPanel.tsx";
import { ModelsTab } from "./ModelsTab.tsx";
import { PeopleTab } from "./PeopleTab.tsx";
import { useJobs, useWaiting, type OperatorProps } from "./queries.ts";
import { SummaryTab } from "./SummaryTab.tsx";

const TABS = [
  { path: "", label: "tabSummary", Tab: SummaryTab, forAdmin: false },
  { path: "rever", label: "tabDecisions", Tab: DecisionsTab, forAdmin: false },
  { path: "recolha", label: "tabCrawl", Tab: CrawlTab, forAdmin: false },
  { path: "modelos", label: "tabModels", Tab: ModelsTab, forAdmin: true },
  { path: "pessoas", label: "tabPeople", Tab: PeopleTab, forAdmin: true },
  { path: "acessos", label: "tabAccess", Tab: AccessTab, forAdmin: true },
] as const;

/**
 * The operator pages. A reader sees the state of the sources and nothing to change, and only an admin
 * sees the models, the people, and the access.
 */
export function OpsPage({ api }: { api: Api }) {
  const { tab = "" } = useParams();
  const open = usePerson().is_operator;
  const chosen = TABS.find(({ path }) => path === tab);
  if (!chosen) {
    return <NotFound />;
  }

  return (
    <main data-testid="ops-page" className="mx-auto max-w-5xl space-y-6 px-4 py-6">
      <PageTitle name={t(open ? chosen.label : "ops")} />
      <h1 className="text-2xl font-bold text-ink">{t(open ? "consoleTitle" : "opsTitle")}</h1>
      {open ? <Console api={api} tab={chosen.path} /> : <HealthPanel api={api} />}
    </main>
  );
}

/** The tabs, once the list of jobs has answered. */
function Console({ api, tab }: OperatorProps & { tab: string }) {
  const jobs = useJobs({ api });
  const isAdmin = usePerson().is_admin;
  const { Tab, forAdmin } = TABS.find(({ path }) => path === tab) ?? TABS[0];
  if (jobs.isError) {
    return (
      <ErrorPanel
        testId="ops-error"
        text={t("errorOps")}
        onRetry={() => {
          void jobs.refetch();
        }}
      />
    );
  }
  if (!jobs.data) {
    return <LoadingPanel testId="ops-loading" />;
  }
  return (
    <>
      <Tabs api={api} />
      {forAdmin && !isAdmin ? (
        <EmptyPanel testId="ops-refused">{t("adminOnly")}</EmptyPanel>
      ) : (
        <Tab api={api} />
      )}
    </>
  );
}

function Tabs(props: OperatorProps) {
  const { total } = useWaiting(props);
  const isAdmin = usePerson().is_admin;
  return (
    <nav aria-label={t("consoleTitle")} className={`${SCROLL_ROW} border-b border-line pb-2`}>
      {TABS.filter(({ forAdmin }) => isAdmin || !forAdmin).map(({ path, label }) => (
        <NavLink
          key={label}
          to={path ? `/ops/${path}` : "/ops"}
          end
          data-testid={`ops-tab-${path || "resumo"}`}
          className="inline-flex min-h-11 shrink-0 items-center gap-2 rounded-lg px-3 text-sm max-sm:px-2.5 font-medium text-soft hover:bg-strong hover:text-ink aria-[current=page]:bg-accent aria-[current=page]:text-on-accent"
        >
          {t(label)}
          {path === "rever" && total > 0 ? (
            <span
              data-testid="ops-waiting"
              className="rounded-full bg-accent-soft px-2 text-xs font-semibold text-link tabular-nums"
            >
              {total}
            </span>
          ) : null}
        </NavLink>
      ))}
    </nav>
  );
}
