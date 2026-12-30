import { Gauge, ListChecks, RefreshCw } from "lucide-react";
import { useParams } from "react-router";

import type { Api } from "../../api/client.ts";
import { t } from "../../i18n/catalog.ts";
import { NotFound } from "../NotFound.tsx";
import { usePerson } from "../person.ts";
import { ErrorPanel, LoadingPanel, PageTitle } from "../States.tsx";
import { ConsoleTabs } from "./ConsoleTabs.tsx";
import { CrawlTab } from "./CrawlTab.tsx";
import { DecisionsTab } from "./DecisionsTab.tsx";
import { HealthPanel } from "./HealthPanel.tsx";
import { useJobs, useWaiting, type OperatorProps } from "./queries.ts";
import { SummaryTab } from "./SummaryTab.tsx";

const TABS = [
  { path: "", id: "resumo", label: "tabSummary", icon: Gauge, Tab: SummaryTab },
  { path: "rever", id: "rever", label: "tabDecisions", icon: ListChecks, Tab: DecisionsTab },
  { path: "recolha", id: "recolha", label: "tabCrawl", icon: RefreshCw, Tab: CrawlTab },
] as const;

/** The state of the races and their sources. A reader sees it and has nothing to change. */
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
      {open ? <Console api={api} Tab={chosen.Tab} /> : <HealthPanel api={api} />}
    </main>
  );
}

/** The tabs, once the list of jobs has answered. */
function Console({ api, Tab }: OperatorProps & { Tab: (typeof TABS)[number]["Tab"] }) {
  const jobs = useJobs({ api });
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
      <Tab api={api} />
    </>
  );
}

function Tabs(props: OperatorProps) {
  const { total } = useWaiting(props);
  return (
    <ConsoleTabs
      name={t("consoleTitle")}
      tabs={TABS.map(({ path, id, label, icon }) => ({
        to: path ? `/ops/${path}` : "/ops",
        id,
        label: t(label),
        icon,
        waiting: path === "rever" ? total : 0,
      }))}
    />
  );
}
