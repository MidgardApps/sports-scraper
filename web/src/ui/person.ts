import { createContext, useContext } from "react";

import type { Person } from "../api/client.ts";

const NOBODY: Person = { name: "", is_operator: false, is_admin: false, security_url: "" };

export const PersonContext = createContext<Person>(NOBODY);

/** Who is signed in. The pages show only to a person, so there always is one. */
export function usePerson(): Person {
  return useContext(PersonContext);
}

/** The strongest role of a person, as the key of its name. */
export function roleOf(person: Person): "admin" | "operator" | "reader" {
  if (person.is_admin) {
    return "admin";
  }
  return person.is_operator ? "operator" : "reader";
}
