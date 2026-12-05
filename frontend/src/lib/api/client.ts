import createClient from "openapi-fetch";
import type { components, paths } from "./schema";

type Problem = components["schemas"]["Problem"];
type SessionEvent = "signed-out" | "not-eligible" | "unconfirmed" | "notice" | "csrf";

let csrf = "";
let sessionVersion = 0;
const requestedVersions = new WeakMap<Request, number>();
let onSessionEvent: ((event: SessionEvent) => void) | undefined;

export function configureSession(token: string, listen?: (event: SessionEvent) => void) {
  if (csrf !== token) sessionVersion++;
  csrf = token;
  if (listen) onSessionEvent = listen;
}

export function clearSessionListener() {
  onSessionEvent = undefined;
}

export const api = createClient<paths>({ credentials: "same-origin", cache: "no-store", redirect: "error" });

api.use({
  onRequest({ request }) {
    requestedVersions.set(request, sessionVersion);
    if (csrf && !["GET", "HEAD"].includes(request.method)) request.headers.set("X-CSRF-Token", csrf);
    return request;
  },
  async onResponse({ request, response, schemaPath }) {
    const version = requestedVersions.get(request);
    if (version !== sessionVersion || schemaPath.startsWith("/api/v1/session") || !onSessionEvent || response.ok) return;
    if (response.status === 401) {
      onSessionEvent("signed-out");
      return;
    }
    if (![403, 409, 503].includes(response.status)) return;
    const body = await response.clone().json().catch(() => null);
    if (version !== sessionVersion) return;
    switch (body?.code) {
      case "AUTH_UNAVAILABLE": onSessionEvent?.("unconfirmed"); break;
      case "NOTICE_ACKNOWLEDGMENT_REQUIRED": onSessionEvent?.("notice"); break;
      case "CSRF_REJECTED": onSessionEvent?.("csrf"); break;
      default: if (response.status === 403) onSessionEvent?.("not-eligible");
    }
  },
});

export class ApiFailure extends Error {
  constructor(readonly status: number, readonly code?: string, readonly reference?: string) {
    super("Request failed");
  }
}

export function responseData<T>(result: { data?: T; error?: unknown; response: Response }): T {
  if (result.response.ok && result.data !== undefined) return result.data;
  const problem = result.error as Partial<Problem> | undefined;
  throw new ApiFailure(result.response.status, problem?.code, problem?.request_id);
}
