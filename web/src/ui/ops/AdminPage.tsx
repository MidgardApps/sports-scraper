import { Bot, KeyRound, Users } from "lucide-react";
import { useParams } from "react-router";

import type { Api } from "../../api/client.ts";
import { t } from "../../i18n/catalog.ts";
import { NotFound } from "../NotFound.tsx";
import { usePerson } from "../person.ts";
import { EmptyPanel, PageTitle } from "../States.tsx";
import { AccessTab } from "./AccessTab.tsx";
import { ConsoleTabs } from "./ConsoleTabs.tsx";
import { ModelsTab } from "./ModelsTab.tsx";
import { PeopleTab } from "./PeopleTab.tsx";

const TABS = [
  { path: "", id: "pessoas", label: "tabPeople", icon: Users, Tab: PeopleTab },
  { path: "acessos", id: "acessos", label: "tabAccess", icon: KeyRound, Tab: AccessTab },
  { path: "modelos", id: "modelos", label: "tabModels", icon: Bot, Tab: ModelsTab },
] as const;

/** Who may use the app, and with which keys. It has nothing about the races, and only an admin sees it. */
export function AdminPage({ api, baseUrl }: { api: Api; baseUrl: string }) {
  const { tab = "" } = useParams();
  const isAdmin = usePerson().is_admin;
  const chosen = TABS.find(({ path }) => path === tab);
  if (!chosen) {
    return <NotFound />;
  }
  const { Tab } = chosen;
  return (
    <main data-testid="admin-page" className="mx-auto max-w-5xl space-y-6 px-4 py-6">
      <PageTitle name={t(chosen.label)} />
      <h1 className="text-2xl font-bold text-ink">{t("administration")}</h1>
      {isAdmin ? (
        <>
          <ConsoleTabs
            name={t("administration")}
            tabs={TABS.map(({ path, id, label, icon }) => ({
              to: path ? `/admin/${path}` : "/admin",
              id,
              label: t(label),
              icon,
            }))}
          />
          <Tab api={api} baseUrl={baseUrl} />
        </>
      ) : (
        <EmptyPanel testId="ops-refused">{t("adminOnly")}</EmptyPanel>
      )}
    </main>
  );
}
