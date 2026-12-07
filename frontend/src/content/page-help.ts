export type PageHelp = { purpose: string; what: string; how: string; means: string };
type RouteKey = "home" | "connect" | "connectAny" | "mesh" | "sources" | "conflicts" | "history" | "evidence" | "add";

export const PAGE_HELP = {
  home: {
    purpose: "See what your agents have saved and where to look next.",
    what: "Home shows recent memories, sources and conflicts.",
    how: "Open Memory Mesh to explore connections.",
    means: "Add and Ask are coming to the website. Today, connected agents use E-BRAIN tools to save and ask.",
  },
  connect: {
    purpose: "Connect Claude Code or Codex to your memory with one command.",
    what: "The installer connects your coding agents. Connecting creates no memory.",
    how: "Choose your starting point and follow the steps. Windows is tested. macOS is unverified.",
    means: "An empty workspace is normal until an agent saves something.",
  },
  connectAny: {
    purpose: "Different agents. One shared memory.",
    what: "Your tool gets an address and you allow it once. Connecting creates no memory.",
    how: "Choose your tool, copy the address, press Allow, then say the test sentence.",
    means: "A tool counts as working only after it has saved something.",
  },
  mesh: {
    purpose: "A map of what E-BRAIN knows and how it connects.",
    what: "This read-only map connects memories, subjects, evidence and sessions.",
    how: "Use Find to search the map. Select a node to inspect its evidence.",
    means: "Connections show how records are linked. Open a record to read the source quotes.",
  },
  sources: {
    purpose: "The original sessions your agents submitted, with their evidence.",
    what: "Sources lists stored sessions.",
    how: "Open a session to see its original quotes and add evidence.",
    means: "A session contributes knowledge to the Mesh and agent answers after E-BRAIN accepts a claim from it. Forgetting is irreversible.",
  },
  conflicts: {
    purpose: "Where sources disagree. You decide.",
    what: "Disputed, quarantined and needs-review items, each with its sources.",
    how: "Open a kind, compare the cards, then choose one or write your own decision.",
    means: "E-BRAIN never picks a winner by itself. Your decision stands until newer evidence appears.",
  },
  history: {
    purpose: "What was true, and what E-BRAIN knew, at any time.",
    what: "History is a read-only view of beliefs and their recorded versions.",
    how: "Filter records or open Look at a past time to choose a date.",
    means: "Valid at refers to the real world. Known at refers to what E-BRAIN had recorded by then.",
  },
  evidence: {
    purpose: "Trace a claim to its quotes, sources and history.",
    what: "Evidence shows where a memory or answer came from.",
    how: "Paste an evidence link or ID, then open quotes or recorded versions.",
    means: "Records are read-only. Forget is the only destructive action here.",
  },
  add: {
    purpose: "Save one source and the claims it supports.",
    what: "Submitting sends claims for E-BRAIN to evaluate. Acceptance depends on its decision.",
    how: "Enter a source and its claims. Preview stores nothing.",
    means: "Change hints are suggestions. Check the decision for each claim.",
  },
} satisfies Record<RouteKey, PageHelp>;
