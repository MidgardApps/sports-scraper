import { createContext, useContext } from "react";

import type { Person } from "../api/client.ts";

const NOBODY: Person = { name: "", is_operator: false };

export const PersonContext = createContext<Person>(NOBODY);

/** Who is signed in. The pages show only to a person, so there always is one. */
export function usePerson(): Person {
  return useContext(PersonContext);
}
