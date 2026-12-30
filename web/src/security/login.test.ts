import assert from "node:assert/strict";
import test, { afterEach, beforeEach } from "node:test";

import { hasPasskeys, login, LoginProblem } from "./login.ts";

const asked: { line: string; body: unknown }[] = [];
let answers: Record<string, unknown> = {};
const real = globalThis.fetch;

/** The answer of a line such as "GET /api/state". A number is a status without data. */
function answer(line: string): Response {
  const found = answers[line];
  return typeof found === "number"
    ? new Response(JSON.stringify({ status: "KO" }), { status: found })
    : new Response(JSON.stringify({ status: "OK", data: found }));
}

beforeEach(() => {
  asked.length = 0;
  answers = {};
  globalThis.fetch = async (path, init) => {
    const line = `${init?.method} ${String(path)}`;
    asked.push({ line, body: init?.body ? JSON.parse(String(init.body)) : undefined });
    return answer(line);
  };
});

afterEach(() => {
  globalThis.fetch = real;
  Reflect.deleteProperty(globalThis, "PublicKeyCredential");
});

const lines = () => asked.map(({ line }) => line);

test("nobody signed in is null, and nothing else is asked", async () => {
  answers = { "GET /api/state": { username: "", authentication_level: 0 } };
  assert.equal(await login.read(), null);
  assert.deepEqual(lines(), ["GET /api/state"]);
});

test("the factors are read after the server has made the row of the person", async () => {
  answers = {
    "GET /api/state": { username: "rui", authentication_level: 1 },
    "GET /api/secondfactor/totp": 404,
    "GET /api/secondfactor/webauthn/credentials": null,
  };
  assert.deepEqual(await login.read(), { username: "rui", app: null, passkeys: [] });
  assert.equal(lines()[1], "POST /api/user/info");
  answers["GET /api/secondfactor/totp"] = { created_at: "2026-12-01T10:00:00Z" };
  answers["GET /api/secondfactor/webauthn/credentials"] = [
    { id: 3, description: "Telemóvel", created_at: "2026-12-02T10:00:00Z", kid: "x" },
  ];
  assert.deepEqual(await login.read(), {
    username: "rui",
    app: { createdAt: "2026-12-01T10:00:00Z", lastUsedAt: "" },
    passkeys: [{ id: 3, name: "Telemóvel", createdAt: "2026-12-02T10:00:00Z" }],
  });
  answers["GET /api/secondfactor/totp"] = 500;
  await assert.rejects(login.read(), new LoginProblem(500));
});

test("the factor comes before the code of the mail", async () => {
  const line = "GET /api/user/session/elevation";
  const cases = [
    [true, false, "factor"],
    [true, true, "factor"],
    [false, false, "mail"],
    [false, true, "none"],
  ] as const;
  for (const [needed, elevated, expected] of cases) {
    answers[line] = { require_second_factor: needed, elevated };
    assert.equal(await login.barrier(), expected);
  }
});

test("each step has its own request", async () => {
  answers["PUT /api/secondfactor/totp/register"] = { base32_secret: "ABCD", otpauth_url: "otp:x" };
  await login.mailCode();
  await login.giveMailCode("AB12CD34");
  await login.giveAppCode("123456");
  assert.deepEqual(await login.startApp(), { address: "otp:x", key: "ABCD" });
  await login.finishApp("654321");
  await login.cancelApp();
  await login.removeApp();
  await login.removePasskey(3);
  assert.deepEqual(asked, [
    { line: "POST /api/user/session/elevation", body: undefined },
    { line: "PUT /api/user/session/elevation", body: { otc: "AB12CD34" } },
    { line: "POST /api/secondfactor/totp", body: { token: "123456" } },
    {
      line: "PUT /api/secondfactor/totp/register",
      body: { algorithm: "SHA1", length: 6, period: 30 },
    },
    { line: "POST /api/secondfactor/totp/register", body: { token: "654321" } },
    { line: "DELETE /api/secondfactor/totp/register", body: undefined },
    { line: "DELETE /api/secondfactor/totp", body: undefined },
    { line: "DELETE /api/secondfactor/webauthn/credential/3", body: undefined },
  ]);
});

/** A browser with passkeys. It gives back what `made` says. */
function installPasskeys(made: () => unknown): void {
  class FakeCredential {
    static parseCreationOptionsFromJSON = (options: unknown) => options;
    static parseRequestOptionsFromJSON = (options: unknown) => options;
    toJSON = () => ({ id: "signed" });
  }
  Object.defineProperty(globalThis, "PublicKeyCredential", {
    value: FakeCredential,
    configurable: true,
  });
  const give = async () => (made() ? new FakeCredential() : null);
  Object.defineProperty(navigator, "credentials", {
    value: { create: give, get: give },
    configurable: true,
  });
}

test("a passkey is made and used with the options of the server", async () => {
  assert.equal(hasPasskeys(), false);
  let made = true;
  installPasskeys(() => made);
  assert.equal(hasPasskeys(), true);
  answers["PUT /api/secondfactor/webauthn/credential/register"] = { publicKey: {} };
  answers["GET /api/secondfactor/webauthn"] = { publicKey: {} };
  await login.addPasskey("Telemóvel");
  await login.givePasskey();
  assert.deepEqual(
    asked.map(({ body }) => body),
    [{ description: "Telemóvel" }, { id: "signed" }, undefined, { response: { id: "signed" } }],
  );
  made = false;
  await assert.rejects(login.givePasskey(), LoginProblem);
});
