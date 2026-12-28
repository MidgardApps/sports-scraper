import { expect, expectAccessible, test } from "./fixtures.ts";

test("a reader sees the live health, no console, and no edit link", async ({ page }) => {
  await page.goto("/ops");
  await expect(page.getByTestId("health-db")).toHaveText("Operacional");
  await expect(page.getByTestId("health-total")).toHaveText("12");
  await expect(page.getByTestId("ops-tab-rever")).toHaveCount(0);
  await expectAccessible(page, "/ops");
  await page.goto("/?past=true&q=Serra");
  await expect(page.getByTestId("event-trail-da-serra-ficticia-2026-sintra")).toBeVisible();
  await expect(page.getByTestId("edit-trail-da-serra-ficticia-2026-sintra")).toHaveCount(0);
});

test("submit form creates a moderated race submission and passes WCAG 2.2 AA", async ({ page }) => {
  await page.goto("/submit");
  await expectAccessible(page, "/submit");
  await page.getByTestId("sub-name").fill("Trail E2E Teste");
  await page.getByTestId("sub-date-year").selectOption(String(new Date().getFullYear() + 1));
  await page.getByTestId("sub-date-month").selectOption("11");
  await page.getByTestId("sub-date-day").selectOption("15");
  await page.getByTestId("sub-municipality").fill("Valongo");
  await page.getByTestId("place-Valongo").click();
  await expect(page.getByTestId("sub-district")).toHaveValue("Porto");
  await page.getByTestId("sub-submit").click();
  await expect(page.getByTestId("sub-ok")).toBeVisible();
});

test("detail, agenda, and prazos pages pass WCAG 2.2 AA", async ({ page }) => {
  for (const route of ["/events/trail-da-serra-ficticia-2026-sintra", "/agenda", "/prazos"]) {
    await page.goto(route);
    await page.waitForLoadState("networkidle");
    await expectAccessible(page, route);
  }
});
