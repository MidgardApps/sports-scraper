import createClient, { type Middleware } from "openapi-fetch";
import type { EditableEvent, EventEdit } from "../edit.ts";
import { endSession } from "../session.ts";
import type { components, paths } from "./schema.d.ts";

export type EventSummary = components["schemas"]["EventSummaryOut"];
export type EventDetail = components["schemas"]["EventDetailOut"];
export type EnrollmentRow = components["schemas"]["EnrollmentRowOut"];
export type FacetsOut = components["schemas"]["FacetsOut"];
type HealthOut = components["schemas"]["HealthOut"];
export type JobStateOut = components["schemas"]["JobStateOut"];
export type ScrapeRunOut = components["schemas"]["ScrapeRunOut"];
export type DiscoveryRunOut = components["schemas"]["DiscoveryRunOut"];
export type SubmissionIn = components["schemas"]["SubmissionIn"];
export type SubmissionPrefill = components["schemas"]["SubmissionPrefillOut"];
type SubmissionOut = components["schemas"]["SubmissionOut"];
type MergeSuggestion = components["schemas"]["MergeSuggestionOut"];
type ReviewPage = components["schemas"]["ReviewPageOut"];
export type Analysis = components["schemas"]["AnalysisOut"];
type ModelProfiles = components["schemas"]["ModelProfilesOut"];
/** What a model can be for. */
export type ModelUse = paths["/api/v1/admin/models/{use}"]["put"]["parameters"]["path"]["use"];
export type ModelProfile = Omit<components["schemas"]["ModelProfileOut"], "use"> & {
  use: ModelUse;
};
export type ModelProvider = components["schemas"]["ProviderOut"];
type ModelEdit = components["schemas"]["ModelProfileEdit"];
type ModelTest = components["schemas"]["ModelTestOut"];
export type Person = components["schemas"]["MeOut"];
export type Token = components["schemas"]["TokenOut"];
type NewToken = components["schemas"]["NewTokenOut"];
/** Somebody with an account at the login server. */
export type Member = components["schemas"]["PersonOut"];
export type Invitation = components["schemas"]["InvitationOut"];
export type NewInvitation = components["schemas"]["InvitationIn"];
export type RoleName = NewInvitation["role"];
type PasswordLink = components["schemas"]["PasswordLinkOut"];
export type AccountLink = components["schemas"]["LinkOut"];
export type MergeSide = components["schemas"]["MergeSideOut"];
type EventQuery = NonNullable<paths["/api/v1/events"]["get"]["parameters"]["query"]>;

// A page has 200 phases, so this is far more than the catalog holds.
const DEADLINE_PAGES = 20;

export interface EventPage {
  items: EventSummary[];
  nextCursor: string | null;
  total: number;
}

/** The API answered that there is nothing at this address. */
export class NotFoundError extends Error {}

/** The enrollment phases, and whether there are more than the page limit reads. */
export interface Deadlines {
  rows: EnrollmentRow[];
  isCut: boolean;
}

/** A crawl is running, so the catalog cannot change now. */
export class CatalogBusyError extends Error {}

/** The API refused a call, and its code and HTTP status say why. */
export class ApiProblem extends Error {
  readonly code: string;
  readonly status: number;

  constructor(code: string, status = 0) {
    super(code);
    this.code = code;
    this.status = status;
  }
}

function problem(error: unknown, response: Response): ApiProblem {
  const code = typeof error === "object" && error !== null && "code" in error ? error.code : "";
  return new ApiProblem(typeof code === "string" ? code : "", response.status);
}

const ME = "/api/v1/auth/me";

/** One place for a login that ended: any other call that answers 401 opens the login page. */
const watchLogin: Middleware = {
  onResponse({ response, schemaPath }) {
    if (response.status === 401 && schemaPath !== ME) {
      endSession();
    }
    return undefined;
  },
};

export function createApi(baseUrl: string, fetchImpl: typeof fetch = fetch) {
  const client = createClient<paths>({ baseUrl, fetch: fetchImpl });
  client.use(watchLogin);
  return {
    /** Who is signed in, or null for nobody. */
    async me(): Promise<Person | null> {
      const { data, error, response } = await client.GET(ME);
      if (response.status === 401) {
        return null;
      }
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    async logout(): Promise<void> {
      const { error, response } = await client.POST("/api/v1/auth/logout");
      if (!response.ok) {
        throw problem(error, response);
      }
    },
    async calendarLinks(): Promise<Token[]> {
      const { data, error, response } = await client.GET("/api/v1/calendar/links");
      if (!data) {
        throw problem(error, response);
      }
      return data.items;
    },
    async addCalendarLink(name: string): Promise<NewToken> {
      const { data, error, response } = await client.POST("/api/v1/calendar/links", {
        body: { name },
      });
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    async deleteCalendarLink(id: string): Promise<void> {
      const { error, response } = await client.DELETE("/api/v1/calendar/links/{link_id}", {
        params: { path: { link_id: id } },
      });
      if (!response.ok) {
        throw problem(error, response);
      }
    },
    /** The tokens of all programs and the calendar links of all people. */
    async tokens(): Promise<Token[]> {
      const { data, error, response } = await client.GET("/api/v1/admin/tokens");
      if (!data) {
        throw problem(error, response);
      }
      return data.items;
    },
    async addToken(name: string, isOperator: boolean): Promise<NewToken> {
      const { data, error, response } = await client.POST("/api/v1/admin/tokens", {
        body: { name, is_operator: isOperator },
      });
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    async deleteToken(id: string): Promise<void> {
      const { error, response } = await client.DELETE("/api/v1/admin/tokens/{token_id}", {
        params: { path: { token_id: id } },
      });
      if (!response.ok) {
        throw problem(error, response);
      }
    },
    /** Everybody who can sign in, by name. */
    async people(): Promise<Member[]> {
      const { data, error, response } = await client.GET("/api/v1/admin/people");
      if (!data) {
        throw problem(error, response);
      }
      return data.items;
    },
    async changeRole(username: string, role: RoleName): Promise<Member> {
      const { data, error, response } = await client.PUT("/api/v1/admin/people/{username}/role", {
        params: { path: { username } },
        body: { role },
      });
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    async removePerson(username: string): Promise<void> {
      const { error, response } = await client.DELETE("/api/v1/admin/people/{username}", {
        params: { path: { username } },
      });
      if (!response.ok) {
        throw problem(error, response);
      }
    },
    /** Mail a person the way to a new password. `isLocked` also ends the old one at once. */
    async sendPasswordLink(username: string, isLocked: boolean): Promise<PasswordLink> {
      const { data, error, response } = await client.POST(
        "/api/v1/admin/people/{username}/password-link",
        { params: { path: { username } }, body: { is_locked: isLocked } },
      );
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    /** Remove the second factor of a person. True when the mail about it left. */
    async resetFactor(username: string): Promise<boolean> {
      const { data, error, response } = await client.POST(
        "/api/v1/admin/people/{username}/factor-reset",
        { params: { path: { username } } },
      );
      if (!data) {
        throw problem(error, response);
      }
      return data.is_told;
    },
    async invitations(): Promise<Invitation[]> {
      const { data, error, response } = await client.GET("/api/v1/admin/invitations");
      if (!data) {
        throw problem(error, response);
      }
      return data.items;
    },
    async invite(body: NewInvitation): Promise<Invitation> {
      const { data, error, response } = await client.POST("/api/v1/admin/invitations", { body });
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    async sendInvitation(id: string): Promise<Invitation> {
      const { data, error, response } = await client.POST(
        "/api/v1/admin/invitations/{link_id}/send",
        { params: { path: { link_id: id } } },
      );
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    async cancelInvitation(id: string): Promise<void> {
      const { error, response } = await client.DELETE("/api/v1/admin/invitations/{link_id}", {
        params: { path: { link_id: id } },
      });
      if (!response.ok) {
        throw problem(error, response);
      }
    },
    /** What the link of a mail is for. It needs no login. */
    async accountLink(token: string): Promise<AccountLink> {
      const { data, error, response } = await client.POST("/api/v1/account-links/preview", {
        body: { token },
      });
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    async choosePassword(token: string, password: string): Promise<void> {
      const { error, response } = await client.POST("/api/v1/account-links/accept", {
        body: { token, password },
      });
      if (!response.ok) {
        throw problem(error, response);
      }
    },
    async events(query: EventQuery): Promise<EventPage> {
      const { data, error } = await client.GET("/api/v1/events", { params: { query } });
      if (error || !data) {
        throw new Error("events");
      }
      return {
        items: data.items,
        nextCursor: data.next_cursor ? data.next_cursor : null,
        total: data.total ?? data.items.length,
      };
    },
    async event(id: string): Promise<EventDetail> {
      const { data, error, response } = await client.GET("/api/v1/events/{event_id}", {
        params: { path: { event_id: id } },
      });
      if (response.status === 404) {
        throw new NotFoundError("event");
      }
      if (error || !data) {
        throw new Error("event");
      }
      return data;
    },
    async municipalities(q: string): Promise<components["schemas"]["MunicipalityOut"][]> {
      const { data, error } = await client.GET("/api/v1/geo/municipalities", {
        params: { query: { q } },
      });
      if (error || !data) {
        throw new Error("municipalities");
      }
      return data;
    },
    async enrollments(query: EventQuery = {}): Promise<Deadlines> {
      const rows: EnrollmentRow[] = [];
      let cursor: string | undefined;
      for (let page = 0; page < DEADLINE_PAGES; page += 1) {
        const { data, error } = await client.GET("/api/v1/calendar/enrollments", {
          params: { query: { ...query, limit: 200, cursor } },
        });
        if (error || !data) {
          throw new Error("enrollments");
        }
        rows.push(...data.items);
        if (!data.next_cursor) {
          return { rows, isCut: false };
        }
        if (data.next_cursor === cursor) {
          break;
        }
        cursor = data.next_cursor;
      }
      return { rows, isCut: true };
    },
    async elevation(id: string): Promise<[number, number][]> {
      const { data, error } = await client.GET("/api/v1/distances/{distance_id}/elevation", {
        params: { path: { distance_id: id } },
      });
      if (error || !data) {
        throw new Error("elevation");
      }
      // The document says pairs. The client library widens a pair to a list.
      return data.samples as [number, number][];
    },
    async facets(query: EventQuery): Promise<FacetsOut> {
      const { data, error } = await client.GET("/api/v1/events/facets", { params: { query } });
      if (error || !data) {
        throw new Error("facets");
      }
      return data;
    },
    async health(): Promise<HealthOut> {
      const { data, error } = await client.GET("/api/v1/health");
      if (error || !data) {
        throw new Error("health");
      }
      return data;
    },
    async adminJobs(): Promise<JobStateOut[]> {
      const { data, error, response } = await client.GET("/api/v1/admin/jobs");
      if (error || !data) {
        throw problem(error, response);
      }
      return data.items;
    },
    async adminRuns(): Promise<ScrapeRunOut[]> {
      const { data, error, response } = await client.GET("/api/v1/admin/runs");
      if (error || !data) {
        throw problem(error, response);
      }
      return data.items;
    },
    async discoveryRuns(): Promise<DiscoveryRunOut[]> {
      const { data, error, response } = await client.GET("/api/v1/admin/discovery-runs");
      if (error || !data) {
        throw problem(error, response);
      }
      return data.items;
    },
    async triggerSync(sourceId = ""): Promise<string> {
      const { data, error, response } = await client.POST("/api/v1/admin/sync", {
        body: { kind: sourceId ? "source" : "full", source_id: sourceId },
      });
      if (error || !data) {
        throw problem(error, response);
      }
      return data.job_id;
    },
    async adminSubmissions(): Promise<SubmissionOut[]> {
      const { data, error, response } = await client.GET("/api/v1/admin/submissions");
      if (error || !data) {
        throw problem(error, response);
      }
      return data.items;
    },
    async approveSubmission(id: string): Promise<SubmissionOut> {
      const { data, error, response } = await client.POST(
        "/api/v1/admin/submissions/{submission_id}/approve",
        {
          params: { path: { submission_id: id } },
          body: { review_note: "" },
        },
      );
      if (error || !data) {
        throw problem(error, response);
      }
      return data;
    },
    async rejectSubmission(id: string): Promise<SubmissionOut> {
      const { data, error, response } = await client.POST(
        "/api/v1/admin/submissions/{submission_id}/reject",
        {
          params: { path: { submission_id: id } },
          body: { review_note: "" },
        },
      );
      if (error || !data) {
        throw problem(error, response);
      }
      return data;
    },
    async mergeSuggestions(): Promise<MergeSuggestion[]> {
      const { data, error, response } = await client.GET("/api/v1/admin/merge-suggestions");
      if (error || !data) {
        throw problem(error, response);
      }
      return data.items;
    },
    async reviewList(): Promise<ReviewPage> {
      const { data, error, response } = await client.GET("/api/v1/admin/review", {
        params: { query: { limit: 200 } },
      });
      if (error || !data) {
        throw problem(error, response);
      }
      return data;
    },
    async mergeEvents(keepId: string, duplicateId: string): Promise<void> {
      const { error } = await client.POST("/api/v1/admin/events/merge", {
        body: { keep_id: keepId, duplicate_id: duplicateId },
      });
      if (error) {
        throw "code" in error && error.code === "catalog_busy"
          ? new CatalogBusyError("merge")
          : new Error("merge");
      }
    },
    async dismissSuggestion(firstId: string, secondId: string): Promise<void> {
      const { response } = await client.POST("/api/v1/admin/merge-suggestions/dismiss", {
        body: { first_id: firstId, second_id: secondId },
      });
      if (!response.ok) {
        throw new Error("dismiss");
      }
    },
    async capabilities(): Promise<{ analysis: boolean }> {
      const { data, error, response } = await client.GET("/api/v1/admin/capabilities");
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    async models(): Promise<ModelProfiles> {
      const { data, error, response } = await client.GET("/api/v1/admin/models");
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    async chooseModel(use: ModelUse, body: ModelEdit): Promise<ModelProfiles> {
      const { data, error, response } = await client.PUT("/api/v1/admin/models/{use}", {
        params: { path: { use } },
        body,
      });
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    /** Delete the choice and its key, so the environment decides again. */
    async resetModel(use: ModelUse): Promise<ModelProfiles> {
      const { data, error, response } = await client.DELETE("/api/v1/admin/models/{use}", {
        params: { path: { use } },
      });
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    async testModel(use: ModelUse): Promise<ModelTest> {
      const { data, error, response } = await client.POST("/api/v1/admin/models/{use}/test", {
        params: { path: { use } },
      });
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    async editableEvent(id: string): Promise<EditableEvent> {
      const { data, error, response } = await client.GET("/api/v1/admin/events/{event_id}", {
        params: { path: { event_id: id } },
      });
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    async editEvent(id: string, body: EventEdit): Promise<EditableEvent> {
      const { data, error, response } = await client.PATCH("/api/v1/admin/events/{event_id}", {
        params: { path: { event_id: id } },
        body,
      });
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    /** Without a file, the server reads the stored link. */
    async analyseEvent(id: string, file: File | null): Promise<Analysis> {
      const upload = file ? { body: file.name, bodySerializer: () => file } : {};
      const { data, error, response } = await client.POST(
        "/api/v1/admin/events/{event_id}/analysis",
        {
          headers: file ? { "Content-Type": "application/pdf" } : {},
          params: { path: { event_id: id } },
          ...upload,
        },
      );
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    async prefillSubmission(url: string): Promise<SubmissionPrefill> {
      const { data, error, response } = await client.POST("/api/v1/submissions/prefill", {
        body: { url },
      });
      if (!data) {
        throw problem(error, response);
      }
      return data;
    },
    async createSubmission(body: SubmissionIn): Promise<SubmissionOut> {
      const { data, error, response } = await client.POST("/api/v1/submissions", { body });
      if (error || !data) {
        throw problem(error, response);
      }
      return data;
    },
  };
}

export type Api = ReturnType<typeof createApi>;
