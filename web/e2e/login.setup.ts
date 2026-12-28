import { expect, test } from "@playwright/test";

import { SESSIONS, signIn, type Role } from "./login.ts";

for (const role of Object.keys(SESSIONS) as Role[]) {
  test(`sign in as ${role}`, async ({ page }) => {
    await signIn(page, role);
    await expect(page.getByTestId("nav-account")).toBeVisible();
    await page.context().storageState({ path: SESSIONS[role] });
  });
}
