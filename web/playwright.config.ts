import { defineConfig, devices } from "@playwright/test";

import { SESSIONS } from "./e2e/login.ts";

const baseURL = process.env.WEB_URL ?? "http://127.0.0.1:5173";
// Every test is a signed-in reader, unless it says otherwise.
const signedIn = { dependencies: ["login"] };

export default defineConfig({
  testDir: "e2e",
  projects: [
    {
      name: "login",
      testMatch: /login\.setup\.ts/,
      use: { ...devices["Desktop Chrome"], storageState: { cookies: [], origins: [] } },
    },
    { name: "desktop", ...signedIn, use: { ...devices["Desktop Chrome"] } },
    {
      name: "mobile",
      ...signedIn,
      testIgnore:
        /explorer\.spec\.ts|map\.spec\.ts|login\.spec\.ts|screens\.spec\.ts|keyboard\.spec\.ts|headers\.spec\.ts/,
      use: { ...devices["Pixel 7"] },
    },
    // WCAG 1.4.10: the narrowest screen a page must fit without sideways scroll.
    {
      name: "narrow",
      ...signedIn,
      testMatch: /a11y\.spec\.ts/,
      use: { ...devices["Desktop Chrome"], viewport: { width: 320, height: 640 } },
    },
  ],
  use: { baseURL, storageState: SESSIONS.reader },
  webServer: {
    command: "npm run dev -- --host 127.0.0.1 --port 5173",
    url: baseURL,
    reuseExistingServer: true,
  },
});
