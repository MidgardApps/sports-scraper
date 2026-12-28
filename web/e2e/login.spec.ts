import { expect, expectAccessible, test } from "./fixtures.ts";
import { signIn } from "./login.ts";

// Nobody is signed in here. The question who is there is answered with 401, and the browser logs it.
test.use({ storageState: { cookies: [], origins: [] }, expectedErrors: [/status of 401/] });

test("a login comes back to the page, and Sair ends it", async ({ page }) => {
  await page.goto("/prazos?past=true");
  await expect(page.getByTestId("login-page")).toBeVisible();
  await expect(page.getByTestId("closing-week")).toHaveCount(0);
  await expectAccessible(page, "the login page");
  expect((await page.request.get("/api/v1/events")).status()).toBe(401);

  await signIn(page, "reader", "/prazos?past=true");
  await expect(page).toHaveURL(/\/prazos\?past=true$/);
  await expect(page.getByTestId("closing-week")).toBeVisible();
  // The browser holds the login in a cookie that no script can read.
  expect(await page.evaluate(() => document.cookie)).toBe("");

  await page.getByTestId("nav-account").click();
  await expect(page.getByTestId("account-name")).toHaveText("Leitora de teste · Leitor");
  await page.getByTestId("sign-out").click();
  await expect(page.getByTestId("login-page")).toBeVisible();
  expect((await page.request.get("/api/v1/events")).status()).toBe(401);
});

test("a person without access is told so", async ({ page }) => {
  await signIn(page, "stranger");
  await expect(page.getByTestId("login-note")).toContainText("não tem acesso");
  await expectAccessible(page, "the login page with a note");
});
