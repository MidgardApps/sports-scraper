import type { Page } from "@playwright/test";

import { expect, expectAccessible, test } from "./fixtures.ts";
import { SESSIONS } from "./login.ts";

const SLUG = "trail-da-serra-ficticia-2026-sintra";
const TABS = [
  ["", "ops-summary-waiting"],
  ["/rever", "ops-review"],
  ["/recolha", "ops-trigger-sync"],
  ["/modelos", "ops-models"],
  ["/pessoas", "people"],
  ["/acessos", "ops-access"],
] as const;

test.use({ storageState: SESSIONS.operator });

async function expectFits(page: Page, where: string) {
  const spill = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  );
  expect(spill, `sideways scroll on ${where}`).toBeLessThanOrEqual(0);
}

test("an operator does not reach the models, the people, and the access", async ({ page }) => {
  await page.goto("/ops/acessos");
  await expect(page.getByTestId("ops-refused")).toBeVisible();
  await expect(page.getByTestId("ops-tab-recolha")).toBeVisible();
  await expect(page.getByTestId("ops-tab-modelos")).toHaveCount(0);
  await expectAccessible(page, "a tab of an admin");
  for (const path of ["models", "tokens", "people", "invitations"]) {
    expect((await page.request.get(`/api/v1/admin/${path}`)).status(), path).toBe(403);
  }
});

test.describe("an admin", () => {
  test.use({ storageState: SESSIONS.admin });

  test("each tab of the console opens by its address and passes WCAG 2.2 AA", async ({ page }) => {
    for (const [path, testId] of TABS) {
      await page.goto(`/ops${path}`);
      await expect(page.getByTestId(testId)).toBeVisible();
      await expect(page.locator('[data-testid$="-loading"]')).toHaveCount(0);
      await expect(page).toHaveURL(new RegExp(`/ops${path}$`));
      await expectAccessible(page, `/ops${path}`);
      await expectFits(page, `/ops${path}`);
    }
  });
});

test("an edit leads back to the filtered list", async ({ page }) => {
  await page.goto("/?past=true&q=Serra");
  const edit = page.getByTestId(`edit-${SLUG}`);
  await expect(edit).toBeVisible();
  await expectAccessible(page, "a list with edit links");
  await expectFits(page, "a list with edit links");

  await edit.click();
  await expect(page.getByTestId("edit-form")).toBeVisible();
  // Unique, without a run of digits that the personal-data guard reads as a phone number.
  await page
    .getByTestId("edit-mandatory_gear_summary")
    .fill(`Copo e apito, versão ${Date.now().toString(36)}`);
  await page.getByTestId("edit-save").click();
  await expect(page.getByTestId("edit-note")).toHaveText("Alterações guardadas.");
  await page.getByTestId("edit-list").click();
  await expect(page).toHaveURL(/\/\?(?=.*past=true)(?=.*q=Serra)/);
  await expect(edit).toBeVisible();
});
