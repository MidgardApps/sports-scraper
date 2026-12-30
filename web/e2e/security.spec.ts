/**
 * The page of the second factor on the login address. The test plays the login server, because the
 * local stack has none. scripts/check-factor.py asks the same requests of the real one.
 */
import type { Page, Route } from "@playwright/test";

import { expect, expectAccessible, test } from "./fixtures.ts";

// A name and not a number, because a passkey belongs to a host name.
const HOST = `http://localhost:${process.env.LOGIN_PORT ?? "5174"}`;
const KEY = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP";
const MAIL_CODE = "AB12CD34";
const WIDTHS = [320, 390, 1440];

interface Stored {
  id: number;
  description: string;
  created_at: string;
  rawId: string;
}

/** Answer as the login server does for a person who has given the password. */
class LoginServer {
  hasApp = false;
  isElevated = false;
  isProven = false;
  passkeys: Stored[] = [];
  private name = "";

  private readonly answers: Record<string, (body: Record<string, string>) => unknown> = {
    "GET /api/state": () => ({ username: "rui", authentication_level: 1 }),
    "POST /api/user/info": () => ({}),
    "GET /api/secondfactor/totp": () =>
      this.hasApp ? { created_at: "2026-12-01T10:00:00Z" } : 404,
    "GET /api/secondfactor/webauthn/credentials": () =>
      this.passkeys.length > 0 ? this.passkeys : null,
    "GET /api/user/session/elevation": () => ({
      elevated: this.isElevated,
      require_second_factor: (this.hasApp || this.passkeys.length > 0) && !this.isProven,
    }),
    "POST /api/user/session/elevation": () => ({}),
    "PUT /api/user/session/elevation": ({ otc }) => {
      this.isElevated = otc === MAIL_CODE;
      return this.isElevated ? {} : 403;
    },
    "PUT /api/secondfactor/totp/register": () => ({
      base32_secret: KEY,
      otpauth_url: `otpauth://totp/auth.example.org:rui?secret=${KEY}&issuer=auth.example.org`,
    }),
    "POST /api/secondfactor/totp/register": ({ token }) => {
      this.hasApp = token === "123456";
      return this.hasApp ? {} : 403;
    },
    "PUT /api/secondfactor/webauthn/credential/register": ({ description = "" }) => {
      this.name = description;
      return {
        publicKey: {
          rp: { name: "Calendário de corridas", id: "localhost" },
          user: { name: "rui", displayName: "Rui", id: "cnVp" },
          challenge: "Y2hhbGxlbmdl",
          pubKeyCredParams: [{ type: "public-key", alg: -7 }],
          authenticatorSelection: { userVerification: "preferred" },
        },
      };
    },
    "POST /api/secondfactor/webauthn/credential/register": ({ rawId = "" }) => {
      const created = "2026-12-02T10:00:00Z";
      this.passkeys.push({ id: 1, description: this.name, created_at: created, rawId });
      return {};
    },
    "GET /api/secondfactor/webauthn": () => ({
      publicKey: {
        challenge: "Y2hhbGxlbmdl",
        rpId: "localhost",
        allowCredentials: this.passkeys.map(({ rawId }) => ({ type: "public-key", id: rawId })),
      },
    }),
    "POST /api/secondfactor/webauthn": () => {
      this.isProven = true;
      return {};
    },
    "DELETE /api/secondfactor/webauthn/credential/1": () => {
      this.passkeys = [];
      return {};
    },
  };

  async answer(route: Route): Promise<void> {
    const request = route.request();
    const line = `${request.method()} ${new URL(request.url()).pathname}`;
    const given = (request.postDataJSON() ?? {}) as Record<string, string>;
    const data = this.answers[line]?.(given) ?? null;
    const status = typeof data === "number" ? data : 200;
    await route.fulfill({ status, json: { status: status === 200 ? "OK" : "KO", data } });
  }
}

async function open(page: Page): Promise<LoginServer> {
  const server = new LoginServer();
  await page.route(`${HOST}/api/**`, (route) => server.answer(route));
  await page.goto(`${HOST}/seguranca`);
  await expect(page.getByTestId("app-panel")).toBeVisible();
  return server;
}

async function expectFits(page: Page, where: string): Promise<void> {
  const before = page.viewportSize();
  for (const width of WIDTHS) {
    await page.setViewportSize({ width, height: 800 });
    const spill = await page.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
    );
    expect(spill, `sideways scroll on ${where} at ${width}`).toBeLessThanOrEqual(0);
  }
  if (before) {
    await page.setViewportSize(before);
  }
}

// The answers that say "no app" and "wrong code" are the point, and the browser logs them.
test.use({ expectedErrors: [/status of (403|404)/] });

test("an app is set up without a camera", async ({ page }) => {
  await open(page);
  await expectAccessible(page, "the page of the second factor");
  await expectFits(page, "/seguranca");
  await page.getByTestId("app-set-up").click();
  await expect(page.getByTestId("mail-code")).toBeFocused();
  await expectAccessible(page, "the code of the mail");
  await page.getByTestId("mail-code").fill("AAAAAAAA");
  await page.getByTestId("mail-send").click();
  await expect(page.getByTestId("mail-problem")).toBeVisible();
  await page.getByTestId("mail-code").fill(MAIL_CODE.toLowerCase());
  await page.getByTestId("mail-send").click();
  await expect(page.getByRole("img", { name: /Código QR/ })).toBeVisible();
  await expect(page.getByTestId("secret")).toHaveValue(/^JBSW Y3DP( \w{4}){6}$/);
  await expectAccessible(page, "the set-up of an app");
  await expectFits(page, "the set-up of an app");
  await page.getByTestId("setup-code").fill("123456");
  await page.getByTestId("setup-send").click();
  await expect(page.getByTestId("security-done")).toContainText("Aplicação ligada");
  await expect(page.getByTestId("app-state")).toContainText("Ligada desde");
});

test("a passkey is added, used, and removed", async ({ page }) => {
  const devices = await page.context().newCDPSession(page);
  await devices.send("WebAuthn.enable");
  await devices.send("WebAuthn.addVirtualAuthenticator", {
    options: {
      protocol: "ctap2",
      transport: "internal",
      hasResidentKey: true,
      hasUserVerification: true,
      isUserVerified: true,
    },
  });
  const server = await open(page);
  server.isElevated = true;
  await page.getByTestId("passkey-name").fill("Telemóvel");
  await page.getByTestId("passkey-add").click();
  await expect(page.getByTestId("passkey-1")).toContainText("Telemóvel");
  await expectAccessible(page, "the page with a passkey");
  const remove = page.getByTestId("passkey-remove-1");
  await remove.click();
  await remove.click();
  await page.getByTestId("gate-passkey").click();
  await expect(page.getByTestId("passkeys-none")).toBeVisible();
  expect(server.isProven).toBe(true);
});

test("the page is only on the login address, with the headers of the app", async ({
  page,
  request,
  baseURL,
}) => {
  const reply = await request.get(`${HOST}/seguranca`);
  expect(reply.status()).toBe(200);
  expect(reply.headers()["content-type"]).toContain("text/html");
  expect(reply.headers()["content-security-policy"]).toContain("script-src 'self'");
  expect(reply.headers()["cache-control"]).toBe("no-cache");
  expect((await request.get(`${baseURL}/seguranca.html`)).status()).toBe(404);
  await page.goto("/conta");
  await expect(page.getByTestId("account-factor")).toHaveCount(0);
});
