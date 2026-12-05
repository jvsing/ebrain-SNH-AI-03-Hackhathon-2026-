import createClient from "openapi-fetch";
import type { components, paths } from "./schema";
import { validResponse } from "./validation";

type Problem = components["schemas"]["Problem"];
type SessionEvent = "signed-out" | "not-eligible" | "unconfirmed" | "notice" | "csrf";

let csrf = "";
let sessionVersion = 0;
const requestedVersions = new WeakMap<Request, number>();
const operations = new WeakMap<Response, string>();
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
    operations.set(response, `${request.method} ${schemaPath}`);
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
  if (result.response.ok) {
    const operation = operations.get(result.response);
    if (result.data !== undefined && operation && validResponse(operation, result.data)) return result.data;
    throw new ApiFailure(502, "UNEXPECTED_RESPONSE");
  }
  const problem = result.error as Partial<Problem> | undefined;
  const code = typeof problem?.code === "string" && /^[A-Z0-9_]{1,80}$/.test(problem.code) ? problem.code : undefined;
  const reference = typeof problem?.request_id === "string" && /^req_[a-f0-9]{16}$/.test(problem.request_id) ? problem.request_id : undefined;
  throw new ApiFailure(result.response.status, code, reference);
}

export function safeMessage(error: unknown) {
  if (error instanceof SyntaxError) return "The server answered in an unexpected form, so nothing is shown.";
  if (!(error instanceof ApiFailure)) return "The API did not answer.";
  if (error.code === "UNEXPECTED_RESPONSE") return "The server answered in an unexpected form, so nothing is shown.";
  if (error.code === "NOTICE_ACKNOWLEDGMENT_REQUIRED") return "The pilot notice must be acknowledged before this can be used.";
  if (error.code === "REVISION_CONFLICT") return "This changed since the preview. Review again.";
  if (error.status === 404 && error.code === "NOT_FOUND") return "Unavailable.";
  if ([404, 405, 501].includes(error.status)) return "Not available yet. This server does not offer this operation, so nothing is shown.";
  if (error.status === 409) return "The request does not fit the current state.";
  if (error.status === 422) return "The server refused this input.";
  if (error.status === 429) return "Too many requests. Wait a moment, then try again.";
  if (error.status === 503) return "The service cannot do this right now.";
  return "Something went wrong on the server.";
}

export async function getReadiness(signal: AbortSignal) {
  const result = await api.GET("/api/ready", { signal });
  if (result.response.status === 503 && result.error && validResponse("GET /api/ready", result.error)) return result.error;
  return responseData(result);
}
