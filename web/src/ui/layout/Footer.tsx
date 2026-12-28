import type { ReactNode } from "react";
import { Link } from "react-router";

import { t } from "../../i18n/catalog.ts";
import { SOURCE_URL } from "../../source.ts";

const LINK = "inline-flex min-h-6 items-center text-link underline";

/** The link to the source code. It shows before the login too, because that page also runs the program. */
export function SourceFooter({ children }: { children?: ReactNode }) {
  return (
    <footer className="mx-auto flex max-w-7xl flex-wrap gap-x-4 px-4 pt-2 pb-6 text-xs text-soft">
      {children}
      <a
        href={SOURCE_URL}
        target="_blank"
        rel="noopener noreferrer"
        data-testid="footer-source"
        className={LINK}
      >
        {t("sourceCode")}
      </a>
    </footer>
  );
}

/** The licences of the photos ask for a way from each photo to its author. */
export function Footer() {
  return (
    <SourceFooter>
      <Link to="/creditos" data-testid="footer-credits" className={LINK}>
        {t("photoCredits")}
      </Link>
    </SourceFooter>
  );
}
