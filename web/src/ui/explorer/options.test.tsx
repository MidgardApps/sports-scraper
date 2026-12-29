import assert from "node:assert/strict";
import test from "node:test";
import { act } from "react";

import { event, fakeApi, page, render } from "../../test/app.ts";

function get(host: ParentNode, testId: string): HTMLElement {
  const found = host.querySelector<HTMLElement>(`[data-testid="${testId}"]`);
  assert.ok(found, testId);
  return found;
}

test("options without races look empty until one of their group is chosen", async () => {
  const view = await render("/");
  const isEmpty = (testId: string) => get(view.host, testId).className.includes("border-dashed");
  assert.deepEqual(
    ["tab-trail", "tab-road", "region-mainland", "region-azores", "bucket-10k"].map(isEmpty),
    [false, true, false, true, true],
  );
  assert.match(get(view.host, "district").textContent ?? "", /Lisboa \(1\)/);
  await act(async () => get(view.host, "tab-trail").click());
  assert.equal(isEmpty("tab-road"), false);
  view.unmount();
});

test("the button of the filter panel counts the races, closes it, and moves to them", async () => {
  const view = await render("/", { ...fakeApi(), events: async () => page([event], null, 7) });
  const toggle = get(view.host, "toggle-filters");
  await act(async () => toggle.click());
  assert.equal(toggle.getAttribute("aria-expanded"), "true");
  assert.equal(get(view.host, "see-races").textContent, "Ver 7 provas");
  await act(async () => get(view.host, "see-races").click());
  assert.equal(toggle.getAttribute("aria-expanded"), "false");
  assert.equal(document.activeElement?.tagName, "SECTION");
  view.unmount();
});

test("a race shows its type by colour, icon, and label", async () => {
  const view = await render("/");
  const card = get(view.host, "list").querySelector("li");
  assert.match(card?.className ?? "", /type-trail/);
  assert.ok(card?.querySelector("svg.type-trail"));
  assert.match(
    card?.textContent ?? "",
    /dom, 14\/06\/2026dom14jun 2026Trail da Serra Ficticia.*Trail.*A fechar/,
  );
  view.unmount();
});

test("the type of race is above the races, and the other filters are in one panel", async () => {
  const view = await render("/");
  const outside = get(view.host, "query-controls").querySelectorAll("input, select, button");
  assert.deepEqual(
    Array.from(outside, (field) => field.getAttribute("data-testid")),
    ["search", "sort"],
  );
  assert.deepEqual(
    Array.from(get(view.host, "chips").querySelectorAll("details"), (group) =>
      group.getAttribute("data-testid"),
    ),
    ["group-place", "group-when", "group-distance", "group-price", "group-more"],
  );
  const types = get(view.host, "tabs");
  assert.equal(types.previousElementSibling, get(view.host, "query-controls"));
  assert.equal(get(view.host, "chips").contains(types), false);
  view.unmount();
});

test("a circuit is offered with its count, filters, and has a chip", async () => {
  const asked: unknown[] = [];
  const base = fakeApi();
  const view = await render("/?circuit=Circuito%20Antigo", {
    ...base,
    events: async (query) => {
      asked.push(query.circuit);
      return page([event]);
    },
    facets: async (query) => ({
      ...(await base.facets(query)),
      circuit: [{ key: "Best Trail Series", count: 3 }],
    }),
  });
  const list = get(view.host, "circuit") as HTMLSelectElement;
  assert.deepEqual(
    Array.from(list.options, (option) => option.textContent),
    ["Qualquer circuito", "Best Trail Series (3)", "Circuito Antigo"],
  );
  assert.equal(get(view.host, "active-circuit").textContent, "Circuito Antigo");
  await act(async () => {
    list.value = "Best Trail Series";
    list.dispatchEvent(new window.Event("change", { bubbles: true }));
  });
  assert.equal(asked.at(-1), "Best Trail Series");
  view.unmount();
});

test("an old period is offered only with the old races", async () => {
  const thisYear = String(new Date().getUTCFullYear());
  const lastYear = String(Number(thisYear) - 1);
  const years = (host: ParentNode) =>
    Array.from((get(host, "period-year") as HTMLSelectElement).options, (option) => option.value);
  const view = await render(`/?date_from=${thisYear}-01-01&date_to=${thisYear}-01-31`);
  assert.equal(years(view.host).includes(lastYear), false);
  // The chosen month always shows, so that the visitor can change it.
  assert.equal((get(view.host, "period-month") as HTMLSelectElement).value, "01");
  await act(async () => get(view.host, "include-past").click());
  assert.ok(years(view.host).includes(lastYear));
  assert.equal((get(view.host, "period-month") as HTMLSelectElement).options.length, 13);
  view.unmount();
});

test("the arrow to an earlier month asks for the old races", async () => {
  const asked: { from?: string | null; to?: string | null }[] = [];
  const view = await render("/?view=calendar&date_from=2099-03-01&date_to=2099-03-31", {
    ...fakeApi(),
    events: async (query) => {
      asked.push({ from: query.date_from, to: query.date_to });
      return page([event]);
    },
  });
  await act(async () => get(view.host, "prev-month").click());
  assert.deepEqual(asked.at(-1), { from: "2099-02-01", to: "2099-02-28" });
  assert.equal(view.host.querySelector("[data-testid=active-past]"), null);
  view.unmount();
  const old = await render("/?view=calendar&date_from=2020-03-01&date_to=2020-03-31");
  await act(async () => get(old.host, "prev-month").click());
  assert.ok(get(old.host, "active-past"));
  old.unmount();
});
