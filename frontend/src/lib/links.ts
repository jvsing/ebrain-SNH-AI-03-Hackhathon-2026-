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

export function pastedRecord(raw: string, kind: RecordTarget["kind"]): RecordTarget | undefined {
  const trimmed = raw.trim();
  const id = trimmed.toLowerCase();
  if (isRecordId(id)) return { kind, id };
  try {
    const { searchParams } = new URL(trimmed, "https://ebrain.invalid");
    for (const candidate of ["snapshot", "memory"] as const) {
      const value = searchParams.getAll(candidate).filter(Boolean).at(-1)?.trim().toLowerCase();
      if (value) return isRecordId(value) ? { kind: candidate, id: value } : undefined;
    }
  } catch { /* The address itself is never opened. */ }
}
