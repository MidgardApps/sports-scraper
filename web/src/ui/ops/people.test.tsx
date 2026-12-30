import assert from "node:assert/strict";
import test from "node:test";

import { ApiProblem, type Api } from "../../api/client.ts";
import { asAdmin, fakeApi, invitation, member, render } from "../../test/app.ts";
import { attr, click, fill, find, has, text, value } from "../../test/dom.ts";

const PATH = "/admin";

function admin(changes: Partial<Api>) {
  return render(PATH, asAdmin({ ...fakeApi(), ...changes }));
}

test("the page lists the people with their role and their last sign-in", async () => {
  const view = await admin({
    people: async () => [
      member,
      { ...member, username: "ana", name: "Ana", role: "admin", is_you: true, last_login_on: null },
      { ...member, username: "eva", name: "Eva", role: null, is_locked: true },
    ],
  });
  assert.match(text(view, "person-rui"), /Rui · rui · rui@example.org/);
  assert.match(text(view, "person-rui"), /Operador · Última entrada: 02\/06\/2026/);
  assert.match(text(view, "person-ana"), /És tu · Administrador · Nunca entrou/);
  assert.equal(has(view, "person-remove-ana"), false, "nobody removes the own access");
  assert.equal(has(view, "person-role-ana"), false);
  assert.match(text(view, "person-eva"), /Sem acesso.*Palavra-passe bloqueada/);
  assert.equal(value(view, "person-role-eva"), "");
  assert.equal(has(view, "person-lock-eva"), false);
  view.unmount();
});

test("a new role is saved only with its button", async () => {
  const sent: unknown[] = [];
  const view = await admin({
    changeRole: async (...args) => {
      sent.push(args);
      return { ...member, role: "admin" };
    },
  });
  assert.equal(has(view, "person-role-save-rui"), false);
  await fill(view, "person-role-rui", "admin", "change");
  assert.deepEqual(sent, []);
  await click(view, "person-role-save-rui");
  assert.deepEqual(sent, [["rui", "admin"]]);
  assert.match(text(view, "people-note"), /tem de voltar a entrar/);
  assert.equal(attr(view, "people-note", "role"), "status");
  view.unmount();
});

test("a person is removed with the second click, and a refusal says why", async () => {
  let refusal = "";
  const removed: string[] = [];
  const view = await admin({
    removePerson: async (username) => {
      if (refusal) {
        throw new ApiProblem(refusal, 409);
      }
      removed.push(username);
    },
  });
  await click(view, "person-remove-rui");
  assert.equal(text(view, "person-remove-rui"), "Confirmar: Remover");
  assert.deepEqual(removed, []);
  await click(view, "person-remove-rui");
  assert.deepEqual(removed, ["rui"]);
  assert.match(text(view, "people-note"), /Pessoa removida/);
  refusal = "last_admin";
  await click(view, "person-remove-rui");
  await click(view, "person-remove-rui");
  assert.equal(text(view, "people-note"), "Tem de haver sempre um administrador.");
  assert.equal(attr(view, "people-note", "role"), "alert");
  view.unmount();
});

test("a link to a new password leaves, and a stolen one is locked first", async () => {
  const sent: unknown[] = [];
  let isSent = true;
  const view = await admin({
    sendPasswordLink: async (...args) => {
      sent.push(args);
      return { is_sent: isSent, expires_at: "2026-06-01T13:00:00Z" };
    },
  });
  await click(view, "person-link-rui");
  assert.match(text(view, "people-note"), /Rui: Ligação enviada. É válida até 01\/06\/2026, 14:00/);
  isSent = false;
  await click(view, "person-link-rui");
  assert.match(text(view, "people-note"), /^O e-mail não foi enviado/);
  await click(view, "person-lock-rui");
  await click(view, "person-lock-rui");
  assert.match(text(view, "people-note"), /está bloqueada, mas o e-mail não foi enviado/);
  assert.deepEqual(sent, [
    ["rui", false],
    ["rui", false],
    ["rui", true],
  ]);
  view.unmount();
});

test("somebody is invited, and the form is empty after", async () => {
  const sent: unknown[] = [];
  let state: "sent" | "failed" = "sent";
  const view = await admin({
    invite: async (body) => {
      sent.push(body);
      return { ...invitation, state };
    },
  });
  await fill(view, "invite-name", "Vitor");
  await fill(view, "invite-email", "vitor@example.org");
  await fill(view, "invite-username", "Vitor");
  await fill(view, "invite-role", "operator", "change");
  await click(view, "invite-send");
  assert.deepEqual(sent, [
    { username: "vitor", name: "Vitor", email: "vitor@example.org", role: "operator" },
  ]);
  assert.equal(text(view, "invite-note"), "Convite enviado.");
  assert.equal(value(view, "invite-name"), "");
  state = "failed";
  await fill(view, "invite-name", "Eva");
  await fill(view, "invite-email", "eva@example.org");
  await fill(view, "invite-username", "eva");
  await click(view, "invite-send");
  assert.match(text(view, "invite-note"), /o e-mail não foi enviado/);
  view.unmount();
});

test("a refused invitation keeps the form", async () => {
  const view = await admin({
    invite: async () => {
      throw new ApiProblem("address_in_use", 409);
    },
  });
  await fill(view, "invite-name", "Vitor");
  await fill(view, "invite-email", "vitor@example.org");
  await fill(view, "invite-username", "vitor");
  await click(view, "invite-send");
  assert.equal(text(view, "invite-note"), "Já há uma pessoa com este e-mail.");
  assert.equal(value(view, "invite-name"), "Vitor");
  view.unmount();
});

test("each invitation says what became of it", async () => {
  const row = (username: string, change: object) => ({
    ...invitation,
    id: username,
    username,
    ...change,
  });
  const done: string[] = [];
  let state: "sent" | "failed" = "sent";
  const view = await admin({
    invitations: async () => [
      row("a", {}),
      row("b", { state: "failed" }),
      row("c", { state: "expired" }),
      row("d", { state: "accepted", email: "", accepted_at: "2026-06-03T09:00:00Z" }),
    ],
    sendInvitation: async (id) => {
      done.push(`send ${id}`);
      return { ...invitation, state };
    },
    cancelInvitation: async (id) => {
      done.push(`cancel ${id}`);
    },
  });
  assert.match(text(view, "invitation-state-a"), /^Enviado, válido até 15\/06\/2026/);
  assert.match(text(view, "invitation-state-b"), /^O e-mail falhou · por Administradora/);
  assert.match(text(view, "invitation-state-c"), /^Expirou em 15\/06\/2026/);
  assert.match(text(view, "invitation-state-d"), /^Aceite em 03\/06\/2026/);
  assert.equal(find(view, "invitation-d")?.querySelector("button"), null);
  assert.equal(text(view, "invitation-cancel-c"), "Apagar");
  await click(view, "invitation-again-b");
  assert.equal(text(view, "invitations-note"), "Convite enviado.");
  state = "failed";
  await click(view, "invitation-again-c");
  assert.match(text(view, "invitations-note"), /não foi enviado/);
  await click(view, "invitation-cancel-a");
  await click(view, "invitation-cancel-a");
  assert.deepEqual(done, ["send b", "send c", "cancel a"]);
  view.unmount();
});

test("the page says when the people are managed elsewhere, and can try again", async () => {
  let isDown = true;
  const answer = async <Data,>(data: Data) => {
    if (isDown) {
      throw new ApiProblem("people_elsewhere", 503);
    }
    return data;
  };
  const view = await admin({
    people: () => answer([member]),
    invitations: () => answer([]),
  });
  assert.match(text(view, "people-error"), /geridas no servidor de início de sessão/);
  assert.ok(has(view, "invitations-error"));
  isDown = false;
  for (const panel of ["people-error", "invitations-error"]) {
    find(view, panel)?.querySelector("button")?.click();
  }
  await click(view, "ops-people", 50);
  assert.ok(has(view, "person-rui"));
  assert.match(text(view, "ops-people"), /Ainda não convidaste ninguém/);
  view.unmount();
});

test("a lost phone: the factor goes, and an old login has to start again", async () => {
  let refusal = "";
  let isTold = true;
  const asked: string[] = [];
  const view = await admin({
    resetFactor: async (username) => {
      asked.push(username);
      if (refusal) {
        throw new ApiProblem(refusal, 403);
      }
      return isTold;
    },
  });
  const reset = async () => {
    await click(view, "person-factor-rui");
    await click(view, "person-factor-rui");
  };
  await click(view, "person-factor-rui");
  assert.deepEqual(asked, []);
  await click(view, "person-factor-rui");
  assert.deepEqual(asked, ["rui"]);
  assert.match(text(view, "people-note"), /Rui: Segundo fator removido. A pessoa foi avisada/);
  isTold = false;
  await reset();
  assert.match(text(view, "people-note"), /Avisa a pessoa/);
  refusal = "factor_not_reset";
  await reset();
  assert.match(text(view, "people-note"), /não foi removido/);
  assert.equal(has(view, "sign-in-again"), false);
  refusal = "login_too_old";
  await reset();
  assert.match(text(view, "people-note"), /há mais de 10 minutos/);
  assert.match(attr(view, "sign-in-again", "href"), /target=%2Fadmin&is_fresh=true$/);
  view.unmount();
});
