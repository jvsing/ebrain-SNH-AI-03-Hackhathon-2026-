import type { Schema } from "../../lib/api/types";
import { percent } from "./messages";

export default function BudgetMeter({ before, after }: { before: Schema<"ImportBudget">; after?: Schema<"ImportBudget"> }) {
  const shown = after ?? before;
  const memories = percent(shown.memories_used, shown.memories_limit);
  const bytes = percent(shown.bytes_used, shown.bytes_limit);
  const used = Math.max(memories, bytes);
  const text = `${after ? "After saving you would use" : "You use"} ${shown.memories_used} of ${shown.memories_limit} memories (${memories}%) `
    + `and ${(shown.bytes_used / 1_000_000).toFixed(2)} of ${(shown.bytes_limit / 1_000_000).toFixed(0)} MB of notes (${bytes}%).`;
  return <div className="budget">
    <meter min={0} max={100} high={90} optimum={0} value={Math.min(used, 100)} aria-label="Your free space used" />
    <p>{text}{after && ` Now: ${before.memories_used} memories.`}{used > 100 && " Over your free space."}</p>
  </div>;
}
