import { ApiFailure, safeMessage } from "../../lib/api/client";

export function percent(used: number, limit: number) {
  return limit > 0 ? Math.round((used / limit) * 100) : 0;
}

export const PAUSED = "Imports are paused for a while because shared storage is almost full. Your agents can still save and read memory. Try again later.";

const BY_CODE: Record<string, string> = {
  IMPORT_RUNNING: "An import is already waiting. Finish or discard it first.",
  IMPORT_DAILY_LIMIT: "You reached today's import limit. Try again tomorrow.",
  IMPORTS_BUSY: "E-BRAIN is busy with other imports. Try again in a few minutes.",
  IMPORTS_PAUSED: PAUSED,
  STORAGE_FULL: "Storage is full. Reading still works. Try again later.",
  STAGING_FULL: "This is more text than one import can hold. Choose less and try again.",
  BUDGET_EXCEEDED: "This does not fit your free space. Untick items or forget older memories, then save again.",
  NOTHING_SELECTED: "Nothing is ticked. Tick at least one item, or discard the import.",
  IMPORT_STATE: "This import has moved on. Reload the page to see its state.",
  INVALID_REPOSITORY: "Write the repository as owner/name.",
  REPOSITORY_NOT_FOUND: "Repository not found or not public.",
  NOT_YOUR_REPOSITORY: "You can import only repositories your account owns.",
  FORK_REFUSED: "Forks are not imported. Choose a repository you started.",
  REPOSITORY_TOO_LARGE: "This repository is too large to import.",
  GITHUB_BUSY: "GitHub is busy. Try again in an hour.",
  GITHUB_UNAVAILABLE: "GitHub did not answer. Try again later.",
};

export const REASONS: Record<string, string> = {
  ...BY_CODE,
  ALREADY_IMPORTED: "All of it was imported before. Nothing was added.",
  NOTHING_TO_IMPORT: "There was nothing with text to import.",
  EXTRACTION_FAILED: "Your agent could not return usable results. Start the import again.",
  INPUT_FORGOTTEN: "You forgot something this import contained, so it was stopped and its text deleted.",
};

export function importMessage(error: unknown): string {
  return (error instanceof ApiFailure && error.code ? BY_CODE[error.code] : undefined) ?? safeMessage(error);
}
