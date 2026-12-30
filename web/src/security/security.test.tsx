import assert from "node:assert/strict";
import { act, createElement } from "react";
import { createRoot } from "react-dom/client";
import test, { afterEach } from "node:test";

import { click, fill, find, has, text, value, wait } from "../test/dom.ts";
import { LoginProblem, type Login, type Security } from "./login.ts";
import { SecurityPage } from "./SecurityPage.tsx";

const NOTHING: Security = { username: "rui", app: null, passkeys: [] };
const APP = { createdAt: "2026-12-01T10:00:00Z", lastUsedAt: "2026-12-20T10:00:00Z" };
const PASSKEY = { id: 3, name: "Portátil", createdAt: "2026-12-02T10:00:00Z" };

/** A login server that notes what it is asked. Without a change, nothing stands in the way. */
function fakeLogin(security: Security | null, changes: Partial<Login> = {}) {
  const done: string[] = [];
  const note =
    (name: string) =>
    async (...args: unknown[]) => {
      done.push([name, ...args].join(" "));
    };
  const login: Login = {
    read: async () => security,
    barrier: async () => "none",
    mailCode: note("mail"),
    giveMailCode: note("mail code"),
    giveAppCode: note("app code"),
    givePasskey: note("passkey"),
    startApp: async () => ({ address: "otpauth://totp/x", key: "ABCDEFGHIJ" }),
    finishApp: note("finish"),
    cancelApp: note("cancel"),
    removeApp: note("remove app"),
    addPasskey: note("add"),
    removePasskey: note("remove"),
    ...changes,
  };
  return { login, done };
}

async function open(login: Login) {
  const host = document.createElement("div");
  document.body.append(host);
  const root = createRoot(host);
  const visited: string[] = [];
  await act(async () => {
    root.render(createElement(SecurityPage, { login, goTo: (to) => visited.push(to) }));
  });
  await wait(20);
  return {
    host,
    visited,
    unmount() {
      root.unmount();
      host.remove();
    },
  };
}

function refuse(status: number) {
  return async () => {
    throw new LoginProblem(status);
  };
}

function installPasskeys(): void {
  Object.defineProperty(globalThis, "PublicKeyCredential", {
    value: Object.assign(() => undefined, { parseCreationOptionsFromJSON: () => undefined }),
    configurable: true,
  });
}

afterEach(() => {
  Reflect.deleteProperty(globalThis, "PublicKeyCredential");
});

test("a person who is not signed in goes to the login, and comes back", async () => {
  const view = await open(fakeLogin(null).login);
  assert.deepEqual(view.visited, ["/?rd=http%3A%2F%2F127.0.0.1%2F"]);
  view.unmount();
});

test("a page that cannot be read can be tried again", async () => {
  let broken = true;
  const { login } = fakeLogin(NOTHING, {
    read: async () => (broken ? refuse(500)() : NOTHING),
  });
  const view = await open(login);
  assert.ok(has(view, "security-error"));
  broken = false;
  await click(view, "retry-button");
  assert.equal(text(view, "security-username"), "rui");
  assert.equal(text(view, "app-state"), "Não está ligada");
  assert.equal(has(view, "app-remove"), false);
  assert.ok(has(view, "passkeys-none"));
  assert.ok(has(view, "passkeys-unknown"), "this browser has no passkeys");
  view.unmount();
});

test("the app is set up with the key as text, after the code of a mail", async () => {
  let barrier: "mail" | "none" = "mail";
  const { login, done } = fakeLogin(NOTHING, {
    barrier: async () => barrier,
    giveMailCode: async (code) => {
      done.push(`mail code ${code}`);
      if (code !== "AB12CD34") {
        throw new LoginProblem(403);
      }
      barrier = "none";
    },
  });
  const view = await open(login);
  await click(view, "app-set-up");
  assert.deepEqual(done, ["mail"]);
  await fill(view, "mail-code", "wrong");
  await click(view, "mail-send");
  assert.match(text(view, "mail-problem"), /não está certo/);
  await click(view, "mail-again");
  await fill(view, "mail-code", " ab12 cd34 ");
  await click(view, "mail-send");
  assert.equal(value(view, "secret"), "ABCD EFGH IJ");
  await click(view, "secret-copy");
  assert.match(text(view, "secret-copy-failed"), /Seleciona o texto/, "jsdom has no clipboard");
  const copied: string[] = [];
  const clipboard = { writeText: async (words: string) => void copied.push(words) };
  Object.defineProperty(navigator, "clipboard", { value: clipboard, configurable: true });
  await click(view, "secret-copy");
  Reflect.deleteProperty(navigator, "clipboard");
  assert.deepEqual(copied, ["ABCD EFGH IJ"]);
  assert.equal(text(view, "secret-copy"), "Copiado");
  assert.equal(has(view, "secret-copy-failed"), false);
  assert.match(text(view, "app-setup"), /baseada no tempo, 6 algarismos, 30 segundos/);
  await wait(50);
  assert.ok(view.host.querySelector("svg[role=img]"), "the QR code is there too");
  await fill(view, "setup-code", "123 456");
  await click(view, "setup-send");
  assert.match(text(view, "security-done"), /^Aplicação ligada/);
  assert.deepEqual(done, [
    "mail",
    "mail code WRONG",
    "mail",
    "mail code AB12CD34",
    "finish 123456",
  ]);
  view.unmount();
});

test("a new phone needs the old one first, and a set-up can stop", async () => {
  let barrier: "factor" | "none" = "factor";
  const { login, done } = fakeLogin(
    { ...NOTHING, app: APP },
    {
      barrier: async () => barrier,
      giveAppCode: async () => {
        barrier = "none";
      },
    },
  );
  const view = await open(login);
  assert.match(
    text(view, "app-state"),
    /Ligada desde 01\/12\/2026 · última utilização: 20\/12\/2026/,
  );
  assert.equal(text(view, "app-set-up"), "Mudar de telemóvel");
  await click(view, "app-set-up");
  assert.equal(has(view, "gate-passkey"), false);
  await click(view, "factor-cancel");
  await click(view, "app-set-up");
  await fill(view, "factor-code", "123456");
  await click(view, "factor-send");
  await click(view, "setup-cancel");
  assert.deepEqual(done, ["cancel"]);
  assert.ok(has(view, "app-panel"));
  view.unmount();
});

test("the app is turned off with the second click", async () => {
  const { login, done } = fakeLogin({ ...NOTHING, app: APP });
  const view = await open(login);
  await click(view, "app-remove");
  assert.deepEqual(done, []);
  await click(view, "app-remove");
  assert.deepEqual(done, ["remove app"]);
  assert.equal(text(view, "security-done"), "Aplicação desligada.");
  view.unmount();
});

test("a passkey opens the way to its own changes", async () => {
  installPasskeys();
  let barrier: "factor" | "none" = "factor";
  let isClosed = true;
  const { login, done } = fakeLogin(
    { ...NOTHING, passkeys: [PASSKEY] },
    {
      barrier: async () => barrier,
      givePasskey: async () => {
        if (isClosed) {
          throw Object.assign(new Error("closed"), { name: "NotAllowedError" });
        }
        barrier = "none";
      },
    },
  );
  const view = await open(login);
  assert.match(text(view, "passkey-3"), /^Portátil · 02\/12\/2026/);
  await click(view, "passkey-remove-3");
  await click(view, "passkey-remove-3");
  assert.equal(has(view, "factor"), false, "there is no app to ask");
  await click(view, "gate-cancel");
  await click(view, "passkey-remove-3");
  await click(view, "passkey-remove-3");
  await click(view, "gate-passkey");
  assert.match(text(view, "security-problem"), /não foi usada/);
  isClosed = false;
  await click(view, "gate-passkey");
  assert.deepEqual(done, ["remove 3"]);
  assert.equal(text(view, "security-done"), "Chave de acesso removida.");
  view.unmount();
});

test("a new passkey needs a name that is free", async () => {
  installPasskeys();
  const problems: [unknown, RegExp][] = [
    [new LoginProblem(409), /com este nome/],
    [new LoginProblem(429), /Espera 10 minutos/],
    [new LoginProblem(500), /Não foi possível/],
    [new TypeError("offline"), /Não foi possível/],
  ];
  let problem: unknown = null;
  const added: string[] = [];
  const { login } = fakeLogin(NOTHING, {
    addPasskey: async (name) => {
      if (problem) {
        throw problem;
      }
      added.push(name);
    },
  });
  const view = await open(login);
  await fill(view, "passkey-name", " Telemóvel ");
  for (const [error, expected] of problems) {
    problem = error;
    await click(view, "passkey-add");
    assert.match(text(view, "security-problem"), expected);
  }
  problem = null;
  await click(view, "passkey-add");
  assert.deepEqual(added, ["Telemóvel"]);
  assert.equal(text(view, "security-done"), "Chave de acesso adicionada.");
  assert.equal(find(view, "security-problem"), null);
  view.unmount();
});
