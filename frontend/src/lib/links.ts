export type RecordTarget = { kind: "memory" | "snapshot"; id: string };

const canonicalId = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;

export function isRecordId(value: string | undefined): value is string {
  return value !== undefined && canonicalId.test(value);
}

export function recordTarget(path: string, search: string): RecordTarget | undefined {
  if (path === "/") {
    const params = [...new URLSearchParams(search)];
    if (params.length !== 1) return;
    const [[kind, id]] = params;
    if ((kind === "memory" || kind === "snapshot") && isRecordId(id)) return { kind, id };
  }
  const [, kind, id] = /^\/records\/(memory|snapshot)\/([^/]+)$/.exec(path) ?? [];
  if ((kind === "memory" || kind === "snapshot") && isRecordId(id)) return { kind, id };
}
