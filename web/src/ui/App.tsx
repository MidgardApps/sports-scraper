import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useMemo } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router";
import type { Api } from "../api/client.ts";
import { AccountPage } from "./account/AccountPage.tsx";
import { Agenda } from "./agenda/Agenda.tsx";
import { CrashPanel } from "./CrashPanel.tsx";
import { CreditsPage } from "./credits/CreditsPage.tsx";
import { Detail } from "./detail/Detail.tsx";
import { EditPage } from "./edit/EditPage.tsx";
import { Explorer } from "./explorer/Explorer.tsx";
import { Content, SkipLink } from "./layout/Content.tsx";
import { Footer } from "./layout/Footer.tsx";
import { Header } from "./layout/Header.tsx";
import { LinkPage } from "./invite/LinkPage.tsx";
import { LoginGate } from "./LoginGate.tsx";
import { AdminPage } from "./ops/AdminPage.tsx";
import { OpsPage } from "./ops/OpsPage.tsx";
import { NotFound } from "./NotFound.tsx";
import { DeadlinesPage } from "./prazos/DeadlinesPage.tsx";
import { SubmitPage } from "./submit/SubmitPage.tsx";

export function App({ api, baseUrl }: { api: Api; baseUrl: string }) {
  const client = useMemo(
    () => new QueryClient({ defaultOptions: { queries: { retry: false } } }),
    [],
  );
  // A new page starts without the failure of the last one.
  const { pathname } = useLocation();
  // A link of a mail is for somebody who cannot sign in yet.
  if (pathname === "/convite" || pathname === "/palavra-passe") {
    return (
      <QueryClientProvider client={client}>
        <LinkPage api={api} baseUrl={baseUrl} />
      </QueryClientProvider>
    );
  }
  return (
    <QueryClientProvider client={client}>
      <LoginGate api={api} baseUrl={baseUrl}>
        <SkipLink />
        <Header />
        <Content>
          <CrashPanel key={pathname}>
            <Routes>
              <Route path="/" element={<Explorer api={api} baseUrl={baseUrl} />} />
              <Route path="/events/:id" element={<Detail api={api} baseUrl={baseUrl} />} />
              <Route path="/events/:id/editar" element={<EditPage api={api} />} />
              <Route path="/agenda" element={<Agenda api={api} baseUrl={baseUrl} />} />
              <Route path="/calendar" element={<DeadlinesPage api={api} baseUrl={baseUrl} />} />
              <Route path="/prazos" element={<DeadlinesPage api={api} baseUrl={baseUrl} />} />
              {/* The addresses of before 2.8.0, which mails and bookmarks can still hold. */}
              <Route path="/ops/pessoas" element={<Navigate to="/admin" replace />} />
              <Route path="/ops/acessos" element={<Navigate to="/admin/acessos" replace />} />
              <Route path="/ops/modelos" element={<Navigate to="/admin/modelos" replace />} />
              <Route path="/ops/:tab?" element={<OpsPage api={api} />} />
              <Route path="/admin/:tab?" element={<AdminPage api={api} baseUrl={baseUrl} />} />
              <Route path="/conta" element={<AccountPage api={api} />} />
              <Route path="/creditos" element={<CreditsPage />} />
              <Route path="/submit" element={<SubmitPage api={api} />} />
              <Route path="*" element={<NotFound />} />
            </Routes>
          </CrashPanel>
        </Content>
        <Footer />
      </LoginGate>
    </QueryClientProvider>
  );
}
