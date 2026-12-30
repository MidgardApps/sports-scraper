import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { login } from "./login.ts";
import { SecurityPage } from "./SecurityPage.tsx";
import "../index.css";

const root = document.getElementById("root");
if (root) {
  createRoot(root).render(
    <StrictMode>
      <SecurityPage login={login} goTo={(address) => window.location.assign(address)} />
    </StrictMode>,
  );
}
