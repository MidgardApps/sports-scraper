import assert from "node:assert/strict";
import test from "node:test";
import { act } from "react";

import { ApiProblem } from "../api/client.ts";
import { endSession } from "../session.ts";
import { asOperator, fakeApi, render, token } from "../test/app.ts";
import { attr, click, has, text, value, wait } from "../test/dom.ts";

const nobody = async () => null;

test("nothing of the app shows without a login, which comes back to the page", async () => {
  let asked = 0;
  const view = await render("/prazos?q=serra", {
    ...fakeApi(),
    me: nobody,
    enrollments: async () => {
      asked += 1;
      return { rows: [], isCut: false };
    },
  });
  assert.equal(
    attr(view, "login", "href"),
    "http://127.0.0.1:8000/api/v1/auth/login?target=%2Fprazos%3Fq%3Dserra",
  );
  assert.equal(has(view, "login-note"), false);
  assert.equal(has(view, "nav-account"), false);
  assert.equal(asked, 0);
  view.unmount();
});

test("the source code is linked before and after the login", async () => {
  for (const api of [{ ...fakeApi(), me: nobody }, fakeApi()]) {
    const view = await render("/", api);
    assert.match(
      attr(view, "footer-source", "href"),
      /^https:\/\/github\.com\/.+\/sports-scraper$/,
    );
    assert.match(text(view, "footer-source"), /AGPL-3\.0/);
    view.unmount();
  }
});

test("a login that failed says why", async () => {
  for (const [outcome, note] of [
    ["failed", /não foi concluído/],
    ["no-access", /não tem acesso/],
  ] as const) {
    const view = await render(`/?login=${outcome}`, { ...fakeApi(), me: nobody });
    assert.match(text(view, "login-note"), note);
    assert.match(attr(view, "login", "href"), /target=%2F$/);
    view.unmount();
  }
  const view = await render("/?login=other", { ...fakeApi(), me: nobody });
  assert.equal(has(view, "login-note"), false);
  view.unmount();
});

test("a service that does not answer is not a missing login", async () => {
  let broken = true;
  const view = await render("/", {
    ...fakeApi(),
    me: async () => {
      if (broken) {
        throw new ApiProblem("", 502);
      }
      return { name: "Ana", is_operator: false, is_admin: false, security_url: "" };
    },
  });
  assert.ok(has(view, "login-error"));
  assert.equal(has(view, "login"), false);
  broken = false;
  await click(view, "retry-button");
  await wait(50);
  assert.ok(has(view, "nav-account"));
  view.unmount();
});

test("a login that ends takes every page away", async () => {
  const view = await render("/ops", asOperator());
  assert.ok(has(view, "ops-tab-rever"));
  await act(async () => endSession());
  await wait(20);
  assert.ok(has(view, "login-page"));
  assert.equal(has(view, "ops-page"), false);
  view.unmount();
});

test("the account page says who it is, and leads out", async () => {
  let broken = true;
  const view = await render("/conta", {
    ...asOperator(),
    logout: async () => {
      if (broken) {
        throw new Error("down");
      }
    },
  });
  assert.equal(text(view, "account-name"), "Operadora · Operador");
  assert.match(text(view, "account-page"), /Ainda não subscreveste/);
  await click(view, "sign-out");
  assert.ok(has(view, "sign-out-failed"));
  broken = false;
  await click(view, "sign-out");
  assert.ok(has(view, "login-page"));
  view.unmount();
});

test("a calendar link can be deleted, and a failed list read again", async () => {
  let broken = true;
  let links = [token];
  const view = await render("/conta", {
    ...fakeApi(),
    calendarLinks: async () => {
      if (broken) {
        throw new Error("down");
      }
      return links;
    },
    deleteCalendarLink: async () => {
      links = [];
    },
  });
  assert.ok(has(view, "links-error"));
  broken = false;
  await click(view, "retry-button");
  assert.match(text(view, "calendar-links"), /^Prazos · Usada em/);
  await click(view, "delete-t1");
  assert.equal(text(view, "delete-t1"), "Confirmar");
  await click(view, "delete-t1");
  assert.equal(has(view, "delete-t1"), false);
  view.unmount();
});

test("a subscription gets an address with a key of its own", async () => {
  const names: string[] = [];
  const codes = ["too_many_links", "other"];
  const view = await render("/prazos?region=mainland", {
    ...fakeApi(),
    addCalendarLink: async (name) => {
      const code = codes.shift();
      if (code) {
        throw new ApiProblem(code, 409);
      }
      names.push(name);
      return { token, secret: "a+b" };
    },
  });
  await click(view, "calendar-subscribe");
  assert.match(text(view, "calendar-problem"), /demasiadas ligações/);
  await click(view, "calendar-subscribe");
  assert.match(text(view, "calendar-problem"), /Não foi possível criar/);
  await click(view, "calendar-subscribe");
  assert.deepEqual(names, ["Prazos, Continente"]);
  const address = "://127.0.0.1:8000/api/v1/calendar/enrollments.ics?region=mainland&key=a%2Bb";
  assert.equal(value(view, "secret"), `http${address}`);
  assert.equal(attr(view, "calendar-open", "href"), `webcal${address}`);
  view.unmount();
});

test("an edit page opened from a filtered list leads back to it", async () => {
  const view = await render("/?region=mainland&view=card", asOperator());
  await click(view, "edit-serra");
  assert.ok(has(view, "edit-form"));
  await click(view, "edit-list");
  assert.ok(has(view, "active-region"));
  assert.equal(attr(view, "view-card", "aria-pressed"), "true");
  view.unmount();
});

test("an edit page opened by its address has no list to go back to", async () => {
  const view = await render("/events/serra/editar", asOperator());
  assert.ok(has(view, "edit-back"));
  assert.equal(has(view, "edit-list"), false);
  view.unmount();
});

test("the account explains the second factor for each role, and leads to its page", async () => {
  const url = "https://auth.example.org/seguranca";
  for (const [isOperator, expected] of [
    [false, /é opcional/],
    [true, /precisa de um segundo fator/],
  ] as const) {
    const view = await render("/conta", {
      ...fakeApi(),
      me: async () => ({
        name: "Rui",
        is_operator: isOperator,
        is_admin: false,
        security_url: url,
      }),
    });
    assert.match(text(view, "account-factor"), expected);
    assert.equal(attr(view, "factor-open", "href"), url);
    view.unmount();
  }
  // A login server of another kind has pages of its own.
  const view = await render("/conta");
  assert.equal(has(view, "account-factor"), false);
  view.unmount();
});
