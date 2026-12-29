import { expect, type Page } from "@playwright/test";

/** The sessions that login.setup.ts makes once, because the API limits the logins of one address. */
export const SESSIONS = {
  reader: "test-results/reader.json",
  operator: "test-results/operator.json",
  admin: "test-results/admin.json",
} as const;

export type Role = keyof typeof SESSIONS;

/** Sign in at the development identity provider of docker-compose.yml, and come back to `path`. */
export async function signIn(page: Page, role: Role | "stranger", path = "/"): Promise<void> {
  await page.goto(path);
  await page.getByTestId("login").click();
  await page.locator(`#${role}`).click();
  await expect(page).toHaveURL(/^http:\/\/[^/]+(?!.*\/authorize)/);
}
