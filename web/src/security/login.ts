/**
 * The part of the login server that changes the second factor. It answers only on its own address,
 * where the browser has the session of the login, so this page is served there (web/nginx.conf).
 */

/** What stands between the person and a change. */
export type Barrier = "none" | "factor" | "mail";

export interface Passkey {
  id: number;
  name: string;
  createdAt: string;
}

export interface Security {
  username: string;
  /** The authenticator app, or null when there is none. */
  app: { createdAt: string; lastUsedAt: string } | null;
  passkeys: Passkey[];
}

/** What a new authenticator app needs: the address in the QR code, and the key to type. */
export interface AppKey {
  address: string;
  key: string;
}

/** The login server refused a request. */
export class LoginProblem extends Error {
  constructor(readonly status: number) {
    super(`status ${status}`);
  }
}

interface AppReply {
  created_at: string;
  last_used_at?: string;
}

interface PasskeyReply {
  id: number;
  description: string;
  created_at: string;
}

const APP = "/api/secondfactor/totp";
const PASSKEY = "/api/secondfactor/webauthn";
const ELEVATION = "/api/user/session/elevation";
// What every authenticator app supports.
const SETTINGS = { algorithm: "SHA1", length: 6, period: 30 };

async function ask<Data>(method: string, path: string, body?: unknown): Promise<Data> {
  const response = await fetch(path, {
    method,
    headers: { "content-type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    throw new LoginProblem(response.status);
  }
  return ((await response.json()) as { data: Data }).data;
}

async function askOrNull<Data>(path: string): Promise<Data | null> {
  try {
    return await ask<Data>("GET", path);
  } catch (error) {
    if (error instanceof LoginProblem && error.status === 404) {
      return null;
    }
    throw error;
  }
}

/** Tell whether this browser can make and use passkeys. */
export function hasPasskeys(): boolean {
  return (
    typeof PublicKeyCredential === "function" &&
    typeof PublicKeyCredential.parseCreationOptionsFromJSON === "function"
  );
}

function answerOf(credential: Credential | null): PublicKeyCredentialJSON {
  if (!(credential instanceof PublicKeyCredential)) {
    throw new LoginProblem(0);
  }
  return credential.toJSON();
}

export const login = {
  /** Read what the person has. Null means that nobody is signed in. */
  async read(): Promise<Security | null> {
    const state = await ask<{ username: string; authentication_level: number }>(
      "GET",
      "/api/state",
    );
    if (state.authentication_level === 0) {
      return null;
    }
    // Until this ran once for a person, the server believes that there is no second factor.
    await ask("POST", "/api/user/info", {});
    const [app, passkeys] = await Promise.all([
      askOrNull<AppReply>(APP),
      askOrNull<PasskeyReply[]>(`${PASSKEY}/credentials`),
    ]);
    return {
      username: state.username,
      app: app && { createdAt: app.created_at, lastUsedAt: app.last_used_at ?? "" },
      passkeys: (passkeys ?? []).map((one) => ({
        id: one.id,
        name: one.description,
        createdAt: one.created_at,
      })),
    };
  },

  async barrier(): Promise<Barrier> {
    const found = await ask<{ require_second_factor: boolean; elevated: boolean }>(
      "GET",
      ELEVATION,
    );
    if (found.require_second_factor) {
      return "factor";
    }
    return found.elevated ? "none" : "mail";
  },

  /** Send a code to the address of the person. */
  async mailCode(): Promise<void> {
    await ask("POST", ELEVATION);
  },

  async giveMailCode(code: string): Promise<void> {
    await ask("PUT", ELEVATION, { otc: code });
  },

  async giveAppCode(code: string): Promise<void> {
    await ask("POST", APP, { token: code });
  },

  async givePasskey(): Promise<void> {
    const { publicKey } = await ask<{ publicKey: PublicKeyCredentialRequestOptionsJSON }>(
      "GET",
      PASSKEY,
    );
    const options = PublicKeyCredential.parseRequestOptionsFromJSON(publicKey);
    const response = answerOf(await navigator.credentials.get({ publicKey: options }));
    await ask("POST", PASSKEY, { response });
  },

  /** Make a key. An app that is already set up stays the right one until `finishApp`. */
  async startApp(): Promise<AppKey> {
    const made = await ask<{ base32_secret: string; otpauth_url: string }>(
      "PUT",
      `${APP}/register`,
      SETTINGS,
    );
    return { address: made.otpauth_url, key: made.base32_secret };
  },

  async finishApp(code: string): Promise<void> {
    await ask("POST", `${APP}/register`, { token: code });
  },

  async cancelApp(): Promise<void> {
    await ask("DELETE", `${APP}/register`);
  },

  async removeApp(): Promise<void> {
    await ask("DELETE", APP);
  },

  async addPasskey(name: string): Promise<void> {
    const path = `${PASSKEY}/credential/register`;
    const { publicKey } = await ask<{ publicKey: PublicKeyCredentialCreationOptionsJSON }>(
      "PUT",
      path,
      { description: name },
    );
    const options = PublicKeyCredential.parseCreationOptionsFromJSON(publicKey);
    await ask("POST", path, answerOf(await navigator.credentials.create({ publicKey: options })));
  },

  async removePasskey(id: number): Promise<void> {
    await ask("DELETE", `${PASSKEY}/credential/${id}`);
  },
};

export type Login = typeof login;
