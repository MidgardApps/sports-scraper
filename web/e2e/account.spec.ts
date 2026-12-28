import { expect, expectAccessible, test } from "./fixtures.ts";
import { SESSIONS } from "./login.ts";

test("a subscribed calendar opens without a login until its link is deleted", async ({
  page,
  playwright,
}) => {
  await page.goto("/prazos?past=true&event_type=trail");
  await page.getByTestId("calendar-subscribe").click();
  const address = await page.getByTestId("secret").inputValue();
  expect(address).toMatch(/\/api\/v1\/calendar\/enrollments\.ics\?.*key=/);
  await expectAccessible(page, "the address of a calendar");

  // A calendar app: no cookie, and only the address.
  const app = await playwright.request.newContext({ storageState: { cookies: [], origins: [] } });
  const feed = await app.get(address);
  expect(feed.status()).toBe(200);
  expect(await feed.text()).toContain("BEGIN:VCALENDAR");
  const key = new URL(address).searchParams.get("key") ?? "";
  const events = new URL(`/api/v1/events?key=${key}`, address).href;
  expect((await app.get(events)).status(), "the key opens calendars alone").toBe(401);

  await page.goto("/conta");
  await expectAccessible(page, "/conta");
  // The newest link is the first one.
  const remove = page.getByTestId("calendar-links").getByRole("button").first();
  await remove.click();
  await expect(remove).toHaveText("Confirmar");
  await remove.click();
  await expect.poll(async () => (await app.get(address)).status()).toBe(401);
  await app.dispose();
});

test.describe("an operator", () => {
  test.use({ storageState: SESSIONS.operator });

  test("gives a program a token", async ({ page, playwright }) => {
    await page.goto("/ops/acessos");
    await page.getByTestId("token-name").fill("Programa de teste");
    await page.getByTestId("token-add").click();
    const secret = await page.getByTestId("secret").inputValue();
    const program = await playwright.request.newContext({
      storageState: { cookies: [], origins: [] },
      extraHTTPHeaders: { Authorization: `Bearer ${secret}` },
    });
    const origin = new URL(page.url()).origin;
    expect((await program.get(`${origin}/api/v1/events`)).status()).toBe(200);
    expect((await program.get(`${origin}/api/v1/admin/jobs`)).status()).toBe(403);
    await program.dispose();
  });
});
