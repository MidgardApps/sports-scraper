import { useState } from "react";

import { formatInstantDay } from "../format.ts";
import { t } from "../i18n/catalog.ts";
import { ConfirmButton } from "../ui/ConfirmButton.tsx";
import { FIELD, FIELD_LABEL, MAIN_BUTTON, PANEL } from "../ui/styles.ts";
import { hasPasskeys, type Passkey, type Security } from "./login.ts";

/** The authenticator app: whether there is one, and what the person can do. */
export function AppPanel(props: {
  app: Security["app"];
  busy: boolean;
  onSetUp: () => void;
  onRemove: () => void;
}) {
  const { app, busy, onSetUp, onRemove } = props;
  return (
    <section data-testid="app-panel" className={`${PANEL} space-y-3 p-5`}>
      <h2 className="text-base font-semibold text-ink">{t("appTitle")}</h2>
      <p className="text-sm text-soft">{t("appHelp")}</p>
      <p data-testid="app-state" className="text-sm font-medium text-ink">
        {app ? `${t("appOn")} ${formatInstantDay(app.createdAt)}` : t("appOff")}
        {app?.lastUsedAt ? ` · ${t("lastUsed")} ${formatInstantDay(app.lastUsedAt)}` : ""}
      </p>
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          data-testid="app-set-up"
          disabled={busy}
          onClick={onSetUp}
          className={MAIN_BUTTON}
        >
          {t(app ? "appNewPhone" : "appSetUp")}
        </button>
        {app ? (
          <ConfirmButton
            testId="app-remove"
            label="appRemove"
            about={t("appTitle")}
            disabled={busy}
            onConfirm={onRemove}
          />
        ) : null}
      </div>
    </section>
  );
}

/** The passkeys: a fingerprint, a face, or a key that plugs in. */
export function PasskeyPanel(props: {
  passkeys: readonly Passkey[];
  busy: boolean;
  onAdd: (name: string) => void;
  onRemove: (passkey: Passkey) => void;
}) {
  const { passkeys, busy, onAdd, onRemove } = props;
  return (
    <section data-testid="passkey-panel" className={`${PANEL} space-y-3 p-5`}>
      <h2 className="text-base font-semibold text-ink">{t("passkeyTitle")}</h2>
      <p className="text-sm text-soft">{t("passkeyHelp")}</p>
      {passkeys.length === 0 ? (
        <p data-testid="passkeys-none" className="text-sm font-medium text-ink">
          {t("passkeyNone")}
        </p>
      ) : (
        <ul className="space-y-2 text-sm text-soft">
          {passkeys.map((one) => (
            <li
              key={one.id}
              data-testid={`passkey-${one.id}`}
              className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-muted px-3 py-2"
            >
              <p className="min-w-0 break-words">
                <span className="font-medium text-ink">{one.name}</span>
                {` · ${formatInstantDay(one.createdAt)}`}
              </p>
              <ConfirmButton
                testId={`passkey-remove-${one.id}`}
                label="passkeyRemove"
                about={one.name}
                disabled={busy}
                onConfirm={() => onRemove(one)}
              />
            </li>
          ))}
        </ul>
      )}
      {hasPasskeys() ? (
        <NewPasskey busy={busy} onAdd={onAdd} />
      ) : (
        <p data-testid="passkeys-unknown" className="text-sm text-soft">
          {t("passkeyUnknown")}
        </p>
      )}
    </section>
  );
}

function NewPasskey({ busy, onAdd }: { busy: boolean; onAdd: (name: string) => void }) {
  const [name, setName] = useState("");
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        onAdd(name.trim());
      }}
      className="flex flex-wrap items-end gap-2"
    >
      <label className={`${FIELD_LABEL} min-w-48 flex-1`}>
        {t("passkeyName")}
        <input
          required
          maxLength={64}
          pattern=".*\S.*"
          data-testid="passkey-name"
          autoComplete="off"
          placeholder={t("passkeyNameHint")}
          value={name}
          onChange={(event) => setName(event.target.value)}
          className={FIELD}
        />
      </label>
      <button type="submit" data-testid="passkey-add" disabled={busy} className={MAIN_BUTTON}>
        {t("passkeyAdd")}
      </button>
    </form>
  );
}
