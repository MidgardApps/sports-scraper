import assert from "node:assert/strict";
import test from "node:test";

import { ApiProblem, type Api } from "../../api/client.ts";
import { fakeApi, render } from "../../test/app.ts";
import { attr, click, fill, has, text } from "../../test/dom.ts";

/** Nobody is signed in, as for everybody who opens such a link. */
function open(path: string, changes: Partial<Api> = {}) {
  return render(path, { ...fakeApi(), me: async () => null, ...changes });
}

test("an invitation asks for a password and leads to the login", async () => {
  const sent: unknown[] = [];
  const view = await open("/convite#t0k3n", {
    accountLink: async (token) => {
      sent.push(token);
      return { ...(await fakeApi().accountLink(token)), needs_second_factor: true };
    },
    choosePassword: async (...args) => {
      sent.push(args);
    },
  });
  assert.equal(has(view, "login-page"), false);
  assert.match(text(view, "link-page"), /Convite para o calendárioOlá, Vitor!/);
  assert.equal(text(view, "link-username"), "vitor");
  assert.ok(has(view, "link-factor"));
  await click(view, "link-show");
  assert.equal(attr(view, "link-password", "type"), "text");
  await click(view, "link-show");
  assert.equal(attr(view, "link-password", "type"), "password");
  await fill(view, "link-password", "cavalo bateria agrafo");
  await click(view, "link-save");
  assert.deepEqual(sent, ["t0k3n", ["t0k3n", "cavalo bateria agrafo"]]);
  assert.ok(has(view, "link-done"));
  assert.match(attr(view, "link-login", "href"), /\/api\/v1\/auth\/login\?target=%2F$/);
  view.unmount();
});

test("a password that is easy to guess can be typed again", async () => {
  const view = await open("/palavra-passe#t0k3n", {
    accountLink: async (token) => ({ ...(await fakeApi().accountLink(token)), kind: "password" }),
    choosePassword: async () => {
      throw new ApiProblem("easy_to_guess", 422);
    },
  });
  assert.match(text(view, "link-page"), /Escolhe a tua palavra-passe/);
  assert.equal(has(view, "link-factor"), false);
  await fill(view, "link-password", "123456789012");
  await click(view, "link-save");
  assert.match(text(view, "link-problem"), /fácil de adivinhar/);
  assert.ok(has(view, "link-save"));
  view.unmount();
});

test("a link that ended says whom to ask", async () => {
  const refuse = async () => {
    throw new ApiProblem("link_invalid", 404);
  };
  for (const [path, changes] of [
    ["/convite", {}],
    ["/convite#old", { accountLink: refuse }],
  ] as const) {
    const view = await open(path, changes);
    assert.match(text(view, "link-invalid"), /já não funciona/, path);
    assert.equal(has(view, "link-password"), false);
    view.unmount();
  }
});

test("a server that does not answer is not the end of the link", async () => {
  let isDown = true;
  const view = await open("/convite#t0k3n", {
    accountLink: async (token) => {
      if (isDown) {
        throw new ApiProblem("people_unavailable", 503);
      }
      return fakeApi().accountLink(token);
    },
  });
  assert.match(text(view, "link-error"), /não responde/);
  isDown = false;
  await click(view, "retry-button", 50);
  assert.ok(has(view, "link-password"));
  view.unmount();
});
