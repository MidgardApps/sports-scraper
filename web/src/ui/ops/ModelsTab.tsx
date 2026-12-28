import { useQueryClient } from "@tanstack/react-query";

import { t } from "../../i18n/catalog.ts";
import { ErrorPanel, LoadingPanel } from "../States.tsx";
import { ModelForm, usesOf } from "./ModelForm.tsx";
import { operatorQuery, useModels, type OperatorProps } from "./queries.ts";

/** Which model each use asks, with which key, and how often. */
export function ModelsTab({ api }: OperatorProps) {
  const models = useModels({ api });
  const queries = useQueryClient();
  if (models.isError) {
    return (
      <ErrorPanel
        testId="models-error"
        text={t("modelsError")}
        onRetry={() => {
          void models.refetch();
        }}
      />
    );
  }
  if (!models.data) {
    return <LoadingPanel testId="models-loading" />;
  }
  const { providers, can_store_keys: canStore } = models.data;
  return (
    <div data-testid="ops-models" className="space-y-4">
      <p className="text-sm text-soft">{t("modelsHelp")}</p>
      {canStore ? null : (
        <p
          data-testid="models-no-vault"
          className="rounded-lg bg-amber-soft px-3 py-2 text-sm text-amber-ink"
        >
          {t("modelsNoVault")}
        </p>
      )}
      {usesOf(models.data).map((profile) => (
        <ModelForm
          key={profile.use}
          api={api}
          profile={profile}
          providers={providers}
          canStore={canStore}
          onChanged={(next) => queries.setQueryData(operatorQuery("models"), next)}
          onSpent={() => {
            void models.refetch();
          }}
        />
      ))}
    </div>
  );
}
