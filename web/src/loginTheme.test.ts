import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";

// The login page is not built by Vite, so its style sheet repeats the colours of the app. On the left
// are the names of the login server.
const PAIRS = {
  background: "page",
  foreground: "ink",
  card: "surface",
  popover: "surface",
  primary: "accent",
  "primary-hover": "accent-hover",
  "primary-foreground": "on-accent",
  muted: "strong",
  "muted-foreground": "soft",
  accent: "strong",
  destructive: "danger",
  "destructive-foreground": "on-danger",
  border: "line",
  input: "edge",
  ring: "accent",
};

/** The colours of the first block after the selector. */
function colours(file: string, selector: string): Record<string, string> {
  const css = readFileSync(new URL(file, import.meta.url), "utf8");
  const from = css.indexOf(selector);
  assert.notEqual(from, -1, selector);
  const block = css.slice(from, css.indexOf("}", from));
  return Object.fromEntries(
    Array.from(block.matchAll(/--([\w-]+): (#\w+);/g), (match) => [match[1], match[2]]),
  );
}

for (const [theme, selector] of [
  ["light", ":root {"],
  ["dark", ".dark {"],
] as const) {
  test(`the login page has the ${theme} colours of the app`, () => {
    const app = colours("index.css", selector);
    const login = colours("../public/login-theme/theme.css", `[data-theme="${theme}"] {`);
    for (const [name, source] of Object.entries(PAIRS)) {
      assert.match(app[source] ?? "", /^#/, source);
      assert.equal(login[name], app[source], name);
    }
  });
}
