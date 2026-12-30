import { t } from "../i18n/catalog.ts";
import { QrCode } from "../ui/QrCode.tsx";
import { SecretBox } from "../ui/SecretBox.tsx";
import { CodeForm } from "./CodeForm.tsx";
import type { AppKey } from "./login.ts";

interface Props {
  made: AppKey;
  username: string;
  onSend: (code: string) => Promise<void>;
  onCancel: () => void;
}

/** A key that a person can read and type: groups of four. */
function grouped(key: string): string {
  return key.replace(/(.{4})(?=.)/g, "$1 ");
}

/** Set up an authenticator app. The key as text is for the phone that shows this page itself. */
export function AppSetup({ made, username, onSend, onCancel }: Props) {
  return (
    <div data-testid="app-setup" className="space-y-4">
      <ol className="list-decimal space-y-4 pl-5 text-sm text-soft">
        <li>{t("setupOpen")}</li>
        <li className="space-y-3">
          <p>{t("setupScan")}</p>
          <QrCode text={made.address} label={t("setupQr")} />
        </li>
        <li className="space-y-3">
          <p>{t("setupType")}</p>
          <SecretBox label={t("setupKey")} value={grouped(made.key)} />
          <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
            <dt>{t("setupName")}</dt>
            <dd className="font-medium break-words text-ink">{username}</dd>
            <dt>{t("setupKind")}</dt>
            <dd className="font-medium text-ink">{t("setupKindTime")}</dd>
          </dl>
        </li>
        <li>{t("setupCode")}</li>
      </ol>
      <CodeForm
        testId="setup"
        label="codeOfApp"
        send="setupDone"
        isDigits
        onSend={onSend}
        onCancel={onCancel}
      />
    </div>
  );
}
