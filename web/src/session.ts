/** The end of a login. The cookie is out of reach of scripts, so the API is who tells. */

const listeners = new Set<() => void>();

/** The API refused the login, or the person signed out. */
export function endSession(): void {
  for (const listener of listeners) {
    listener();
  }
}

/** Call `listener` when the login ends. The result stops it. */
export function onSessionEnd(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/** Where the login starts. It comes back to `target`, a path of this app. */
export function loginHref(baseUrl: string, target: string): string {
  return `${baseUrl}/api/v1/auth/login?${new URLSearchParams({ target }).toString()}`;
}

/** This page without the note that a failed login left in its address. */
export function returnPath(pathname: string, search: string): string {
  const params = new URLSearchParams(search);
  params.delete("login");
  const rest = params.toString();
  return rest ? `${pathname}?${rest}` : pathname;
}
