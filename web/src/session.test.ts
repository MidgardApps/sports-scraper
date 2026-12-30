import assert from "node:assert/strict";
import test from "node:test";

import { endSession, loginHref, onSessionEnd, returnPath } from "./session.ts";

test("every listener hears the end of the login until it stops", () => {
  const heard: string[] = [];
  const stopFirst = onSessionEnd(() => heard.push("first"));
  const stopSecond = onSessionEnd(() => heard.push("second"));
  endSession();
  stopFirst();
  endSession();
  stopSecond();
  endSession();
  assert.deepEqual(heard, ["first", "second", "second"]);
});

test("the login comes back to the page with its filters", () => {
  assert.equal(
    loginHref("https://races.example", "/?q=serra&past=1"),
    "https://races.example/api/v1/auth/login?target=%2F%3Fq%3Dserra%26past%3D1",
  );
});

test("a fresh login asks for the password again", () => {
  assert.equal(
    loginHref("https://races.example", "/admin", true),
    "https://races.example/api/v1/auth/login?target=%2Fadmin&is_fresh=true",
  );
});

test("the note of a failed login is not part of the page", () => {
  assert.equal(returnPath("/", "?login=failed"), "/");
  assert.equal(returnPath("/prazos", "?login=failed&q=serra"), "/prazos?q=serra");
  assert.equal(returnPath("/conta", ""), "/conta");
});
