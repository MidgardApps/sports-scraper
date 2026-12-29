import type { Page } from "@playwright/test";

import { expect, expectAccessible, test } from "./fixtures.ts";
import { SESSIONS } from "./login.ts";

/** A phone, a small phone, a tablet, and a wide screen. */
const WIDTHS = [320, 390, 768, 1440];
const NEW_PASSWORD = "cavalo bateria agrafo correto";

async function expectFitsEverywhere(page: Page, where: string) {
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

/** Read the newest mail for an address at the mail server of the local stack (api/dev/mailbox.py). */
async function linkFor(page: Page, address: string): Promise<string> {
  const start = await page.request.get("/api/v1/auth/login", { maxRedirects: 0 });
  const mails = new URL(`/mails/${address}`, start.headers().location);
  const text = await (await page.request.get(mails.href)).text();
  return /https?:\/\/\S+#\S+/.exec(text)?.[0] ?? "";
}

test.use({ storageState: SESSIONS.admin });

test("an invited person chooses a password, changes role, and leaves", async ({
  page,
  browser,
}, info) => {
  const name = `eva-${info.project.name}-${Date.now()}`;
  const address = `${name}@example.org`;
  await page.goto("/ops/pessoas");
  await page.getByTestId("invite-name").fill("Eva de Teste");
  await page.getByTestId("invite-email").fill(address);
  await page.getByTestId("invite-username").fill(name);
  await page.getByTestId("invite-role").selectOption("operator");
  await page.getByTestId("invite-send").click();
  await expect(page.getByTestId("invite-note")).toHaveText("Convite enviado.");
  await expect(page.getByTestId(`invitation-state-${name}`)).toContainText("Enviado, válido até");
  await expectAccessible(page, "the people of the console");
  await expectFitsEverywhere(page, "/ops/pessoas");

  const link = await linkFor(page, address);
  expect(link).toContain("/convite#");
  const stranger = await browser.newContext({ storageState: { cookies: [], origins: [] } });
  const guest = await stranger.newPage();
  await guest.goto(link);
  await expect(guest.getByTestId("link-username")).toHaveText(name);
  await expect(guest.getByTestId("link-factor")).toBeVisible();
  await expectAccessible(guest, "the page of an invitation");
  await expectFitsEverywhere(guest, "/convite");
  await guest.getByTestId("link-password").fill(NEW_PASSWORD);
  await guest.getByTestId("link-save").click();
  await expect(guest.getByTestId("link-done")).toBeVisible();
  await expectAccessible(guest, "the end of an invitation");
  await guest.reload();
  await expect(guest.getByTestId("link-invalid")).toBeVisible();
  await stranger.close();

  await page.reload();
  await expect(page.getByTestId(`invitation-state-${name}`)).toContainText("Aceite em");
  await expect(page.getByTestId(`person-${name}`)).toContainText("Nunca entrou");
  await page.getByTestId(`person-role-${name}`).selectOption("reader");
  await page.getByTestId(`person-role-save-${name}`).click();
  await expect(page.getByTestId("people-note")).toContainText("Função guardada");
  await page.getByTestId(`person-link-${name}`).click();
  await expect(page.getByTestId("people-note")).toContainText("Ligação enviada");
  expect(await linkFor(page, address)).toContain("/palavra-passe#");
  const remove = page.getByTestId(`person-remove-${name}`);
  await remove.click();
  await expect(remove).toHaveText("Confirmar: Remover");
  await remove.click();
  await expect(page.getByTestId(`person-${name}`)).toHaveCount(0);
});

test("a mail that no server takes is shown, and the invitation can go", async ({ page }, info) => {
  const name = `refused-${info.project.name}-${Date.now()}`;
  await page.goto("/ops/pessoas");
  await page.getByTestId("invite-name").fill("Sem Correio");
  await page.getByTestId("invite-email").fill(`${name}@example.org`);
  await page.getByTestId("invite-username").fill(name);
  await page.getByTestId("invite-send").click();
  await expect(page.getByTestId("invite-note")).toContainText("não foi enviado");
  await expect(page.getByTestId(`invitation-state-${name}`)).toContainText("O e-mail falhou");
  const cancel = page.getByTestId(`invitation-cancel-${name}`);
  await cancel.click();
  await cancel.click();
  await expect(page.getByTestId(`invitation-${name}`)).toHaveCount(0);
});
