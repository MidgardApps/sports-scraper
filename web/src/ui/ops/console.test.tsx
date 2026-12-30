import assert from "node:assert/strict";
import test from "node:test";

import { ApiProblem, type Api } from "../../api/client.ts";
import { asAdmin, asOperator, fakeApi, models, render, token } from "../../test/app.ts";
import { attr, click, fill, find, has, text, value } from "../../test/dom.ts";

async function unlocked(path: string, api: Api = fakeApi()) {
  const view = await render(path, asAdmin(api));
  return { ...view, end: view.unmount };
}

test("a reader sees the state of the sources on every tab, and nothing to change", async () => {
  for (const path of ["/ops", "/ops/rever", "/ops/recolha"]) {
    const view = await render(path);
    assert.ok(has(view, "ops-health"), path);
    assert.equal(has(view, "ops-tab-rever"), false, path);
    assert.equal(has(view, "nav-ops"), false, path);
    view.unmount();
  }
});

test("an operator has the console and not the administration", async () => {
  const refused: string[] = [];
  const api = asOperator({
    ...fakeApi(),
    models: async () => {
      refused.push("models");
      return models;
    },
    tokens: async () => {
      refused.push("tokens");
      return [token];
    },
  });
  for (const path of ["", "/modelos", "/acessos"]) {
    const view = await render(`/admin${path}`, api);
    assert.equal(text(view, "ops-refused"), "Só um administrador pode ver esta página.");
    assert.equal(has(view, "ops-tab-modelos"), false, path);
    assert.equal(has(view, "nav-admin"), false, path);
    assert.ok(has(view, "nav-ops"), path);
    view.unmount();
  }
  const console = await render("/ops", api);
  for (const tab of ["resumo", "rever", "recolha"]) {
    assert.ok(has(console, `ops-tab-${tab}`), tab);
  }
  console.unmount();
  assert.deepEqual(refused, [], "the page asks for nothing that the server refuses");
});

test("an admin has the administration apart from the races, also at the old addresses", async () => {
  for (const [path, tab] of [
    ["/ops/pessoas", "pessoas"],
    ["/ops/acessos", "acessos"],
    ["/ops/modelos", "modelos"],
  ] as const) {
    const view = await render(path, asAdmin());
    assert.ok(has(view, "admin-page"), path);
    assert.equal(attr(view, `ops-tab-${tab}`, "aria-current"), "page");
    assert.equal(has(view, "ops-tab-recolha"), false, path);
    assert.equal(attr(view, "nav-admin", "aria-current"), "page");
    view.unmount();
  }
});

test("the account names the strongest role", async () => {
  for (const [api, role] of [
    [fakeApi(), "Leitora · Leitor"],
    [asOperator(), "Operadora · Operador"],
    [asAdmin(), "Administradora · Administrador"],
  ] as const) {
    const view = await render("/conta", api);
    assert.equal(text(view, "account-name"), role);
    view.unmount();
  }
});

test("a tab that does not exist is a page that does not exist", async () => {
  const view = await render("/ops/outra");
  assert.equal(has(view, "ops-page"), false);
  view.unmount();
  const other = await render("/admin/outra", asAdmin());
  assert.equal(has(other, "admin-page"), false);
  other.unmount();
});

test("the summary counts what waits and links to it", async () => {
  const view = await unlocked("/ops", {
    ...fakeApi(),
    reviewList: async () => ({ items: [], total: 4 }),
  });
  assert.equal(attr(view, "ops-tab-resumo", "aria-current"), "page");
  assert.equal(text(view, "ops-waiting"), "5");
  assert.match(text(view, "ops-summary-waiting"), /1Submissões4Provas a rever/);
  assert.match(text(view, "ops-summary-failures"), /Sem falhas recentes/);
  assert.ok(has(view, "ops-health"));
  await click(view, "ops-tab-rever");
  assert.ok(has(view, "ops-submissions"));
  assert.ok(has(view, "ops-duplicates"));
  assert.ok(has(view, "ops-review"));
  view.end();
});

test("nothing waiting is said, and the last failures are listed", async () => {
  const [job] = await fakeApi().adminJobs();
  const [run] = await fakeApi().adminRuns();
  assert.ok(job && run);
  const view = await unlocked("/ops", {
    ...fakeApi(),
    adminSubmissions: async () => [],
    adminJobs: async () => [{ ...job, status: "error", error: "worker stopped" }],
    adminRuns: async () => [{ ...run, status: "failed", error_summary: "HTTP 503" }, run],
  });
  assert.match(text(view, "ops-summary-waiting"), /Nada à espera/);
  assert.equal(has(view, "ops-waiting"), false);
  assert.match(text(view, "ops-summary-failures"), /worker stopped.*HTTP 503/);
  await click(view, "ops-tab-rever");
  assert.match(text(view, "ops-page"), /Nenhuma submissão/);
  view.end();
});

test("the models tab says where each model and key come from", async () => {
  const view = await unlocked("/admin/modelos");
  assert.match(text(view, "state-worker"), /^ProntoHoje: 7\/100Escolhido aquiChave de API: /);
  assert.match(text(view, "state-analysis"), /^ProntoHoje: 0\/20Do ficheiro \.env$/);
  assert.match(text(view, "state-prefill"), /^Sem chaveHoje: 0\/10$/);
  assert.match(text(view, "state-results"), /^Sem chaveHoje: 0\/0$/);
  assert.equal(has(view, "state-poems"), false);
  assert.match(text(view, "model-analysis"), /não pode ser lida.*endereço próprio/);
  assert.match(attr(view, "key-worker", "placeholder"), /Guardada/);
  assert.match(attr(view, "key-analysis", "placeholder"), /\.env/);
  assert.match(attr(view, "key-prefill", "placeholder"), /Obrigatória/);
  assert.equal(find<HTMLButtonElement>(view, "test-prefill")?.disabled, true);
  assert.equal(has(view, "reset-prefill"), false);
  view.end();
});

test("a new provider takes its own model and key, and the key field is empty after", async () => {
  const sent: unknown[] = [];
  const view = await unlocked("/admin/modelos", {
    ...fakeApi(),
    chooseModel: async (use, body) => {
      sent.push([use, body]);
      return models;
    },
  });
  await fill(view, "key-worker", "typed-for-gemini");
  await fill(view, "provider-worker", "anthropic", "change");
  assert.equal(value(view, "model-name-worker"), "claude-a");
  assert.equal(value(view, "key-worker"), "", "a key never moves to another provider");
  assert.match(attr(view, "key-worker", "placeholder"), /Obrigatória/);
  await fill(view, "key-worker", " fictional-key ");
  await fill(view, "budget-worker", "50");
  await click(view, "save-worker");
  assert.deepEqual(sent, [
    [
      "worker",
      { provider: "anthropic", model: "claude-a", daily_budget: 50, api_key: "fictional-key" },
    ],
  ]);
  assert.equal(value(view, "key-worker"), "");
  assert.equal(text(view, "note-worker"), "Guardado.");
  await fill(view, "model-name-worker", "gemini-b");
  await click(view, "save-worker");
  assert.deepEqual(sent[1], [
    "worker",
    { provider: "gemini", model: "gemini-b", daily_budget: 100 },
  ]);
  view.end();
});

test("a test says how long the model took, and why it failed", async () => {
  let broken = false;
  const view = await unlocked("/admin/modelos", {
    ...fakeApi(),
    testModel: () =>
      broken
        ? Promise.reject(new ApiProblem("llm_budget", 429))
        : Promise.resolve({ model: "gemini-a", milliseconds: 812 }),
  });
  await click(view, "test-worker");
  assert.equal(text(view, "note-worker"), "gemini-a: respondeu em 812 ms.");
  broken = true;
  await click(view, "test-worker");
  assert.match(text(view, "problem-worker"), /limite diário/);
  assert.equal(text(view, "note-worker"), "");
  view.end();
});

test("a reset asks twice before it deletes the key", async () => {
  const uses: string[] = [];
  const view = await unlocked("/admin/modelos", {
    ...fakeApi(),
    resetModel: async (use) => {
      uses.push(use);
      return models;
    },
  });
  await click(view, "reset-worker");
  assert.deepEqual(uses, []);
  assert.match(text(view, "reset-worker"), /Apagar a escolha/);
  await click(view, "reset-worker");
  assert.deepEqual(uses, ["worker"]);
  view.end();
});

test("a server that cannot store keys says so and has no key field", async () => {
  const view = await unlocked("/admin/modelos", {
    ...fakeApi(),
    models: async () => ({ ...models, can_store_keys: false }),
  });
  assert.ok(has(view, "models-no-vault"));
  assert.equal(has(view, "key-worker"), false);
  view.end();
});

test("models that cannot be read can be asked again", async () => {
  let broken = true;
  const view = await unlocked("/admin/modelos", {
    ...fakeApi(),
    models: () => (broken ? Promise.reject(new Error("down")) : Promise.resolve(models)),
  });
  assert.ok(has(view, "models-error"));
  broken = false;
  await click(view, "retry-button");
  assert.ok(has(view, "model-worker"));
  view.end();
});

test("a new token shows its text once, and a deleted one asks twice", async () => {
  const made: unknown[] = [];
  const gone: string[] = [];
  let tokens = [
    token,
    {
      ...token,
      id: "t2",
      kind: "program",
      name: "Painel",
      is_operator: true,
      owner_name: "",
      last_used_on: null,
    },
  ];
  const view = await unlocked("/admin/acessos", {
    ...fakeApi(),
    tokens: async () => tokens,
    addToken: async (name, isOperator) => {
      made.push([name, isOperator]);
      return { token, secret: "fictional" };
    },
    deleteToken: async (id) => {
      gone.push(id);
      tokens = tokens.filter((row) => row.id !== id);
    },
  });
  assert.match(
    text(view, "ops-tokens"),
    /Prazos · Calendário · Leitor · Leitora · Usada em .*Painel · Programa · Operador · Nunca usada/,
  );
  assert.equal(has(view, "secret"), false);
  await fill(view, "token-name", "Skadi");
  await click(view, "token-operator");
  await click(view, "token-add");
  assert.deepEqual(made, [["Skadi", true]]);
  assert.equal(value(view, "secret"), "fictional");
  assert.equal(value(view, "token-name"), "");
  await click(view, "delete-t2");
  assert.deepEqual(gone, []);
  await click(view, "delete-t2");
  assert.deepEqual(gone, ["t2"]);
  assert.equal(has(view, "delete-t2"), false);
  view.end();
});

test("tokens that cannot be read, made, or deleted say so", async () => {
  let broken = true;
  const down = () => Promise.reject(new Error("down"));
  const view = await unlocked("/admin/acessos", {
    ...fakeApi(),
    tokens: () => (broken ? down() : Promise.resolve([token])),
    addToken: down,
    deleteToken: down,
  });
  assert.ok(has(view, "tokens-error"));
  broken = false;
  await click(view, "retry-button");
  await fill(view, "token-name", "Skadi");
  await click(view, "token-add");
  assert.ok(has(view, "token-failed"));
  await click(view, "delete-t1");
  await click(view, "delete-t1");
  assert.ok(has(view, "ops-tokens-problem"));
  assert.ok(has(view, "delete-t1"));
  view.end();
});
