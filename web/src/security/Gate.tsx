import { t } from "../i18n/catalog.ts";
import { MAIN_BUTTON, PANEL, QUIET_BUTTON } from "../ui/styles.ts";
import { CodeForm } from "./CodeForm.tsx";
import { hasPasskeys, type Barrier, type Login, type Security } from "./login.ts";
import { useWork } from "./useWork.ts";

interface Props {
  login: Login;
  security: Security;
  barrier: Exclude<Barrier, "none">;
  /** The person passed this one. There can be another. */
  onPass: () => Promise<void>;
  onCancel: () => void;
}

/** Ask who is there before a change, so a page that somebody left open is not enough. */
export function Gate(props: Props) {
  const { barrier } = props;
  return (
    <section data-testid={`gate-${barrier}`} className={`${PANEL} space-y-3 p-5`}>
      <h2 className="text-base font-semibold text-ink">{t("gateTitle")}</h2>
      {barrier === "mail" ? <MailGate {...props} /> : <FactorGate {...props} />}
    </section>
  );
}

function MailGate({ login, onPass, onCancel }: Props) {
  const { busy, problem, run } = useWork();
  return (
    <>
      <p className="text-sm text-soft">{t("gateMail")}</p>
      <CodeForm
        testId="mail"
        label="codeOfMail"
        send="gateSend"
        onSend={async (code) => {
          await login.giveMailCode(code);
          await onPass();
        }}
        onCancel={onCancel}
      >
        <button
          type="button"
          data-testid="mail-again"
          disabled={busy}
          onClick={() => {
            void run(login.mailCode);
          }}
          className={QUIET_BUTTON}
        >
          {t("gateMailAgain")}
        </button>
      </CodeForm>
      <Problem text={problem} />
    </>
  );
}

function FactorGate({ login, security, onPass, onCancel }: Props) {
  const { busy, problem, run } = useWork("passkeyStopped");
  const canUsePasskey = security.passkeys.length > 0 && hasPasskeys();
  return (
    <>
      <p className="text-sm text-soft">{t("gateFactor")}</p>
      {canUsePasskey ? (
        <button
          type="button"
          data-testid="gate-passkey"
          disabled={busy}
          onClick={() => {
            void run(async () => {
              await login.givePasskey();
              await onPass();
            });
          }}
          className={MAIN_BUTTON}
        >
          {t("gatePasskey")}
        </button>
      ) : null}
      <Problem text={problem} />
      {security.app ? (
        <CodeForm
          testId="factor"
          label="codeOfApp"
          send="gateSend"
          isDigits
          onSend={async (code) => {
            await login.giveAppCode(code);
            await onPass();
          }}
          onCancel={onCancel}
        />
      ) : (
        <button type="button" data-testid="gate-cancel" onClick={onCancel} className={QUIET_BUTTON}>
          {t("securityCancel")}
        </button>
      )}
      <p className="text-sm text-soft">{t("gateLost")}</p>
    </>
  );
}

export function Problem({ text }: { text: string }) {
  return text ? (
    <p data-testid="security-problem" role="alert" className="text-sm text-danger-ink">
      {text}
    </p>
  ) : null;
}
