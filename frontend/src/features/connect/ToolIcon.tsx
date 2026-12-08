import { Bot, CodeXml, Plug, SquareTerminal } from "lucide-react";
import type { ReactNode } from "react";

/** Simple marks drawn here, so the page loads nothing from other sites. They are not the vendors' official logos. */
function Mark({ children }: { children: ReactNode }) {
  return <svg viewBox="0 0 32 32" width="24" height="24" aria-hidden="true">{children}</svg>;
}

const ICONS: Record<string, ReactNode> = {
  claude: <Mark><g stroke="#d97757" strokeWidth="2.6" strokeLinecap="round">
    {Array.from({ length: 12 }, (_, i) => <line key={i} x1="16" y1="12.5" x2="16" y2={i % 2 ? 5 : 3} transform={`rotate(${i * 30} 16 16)`} />)}
  </g><circle cx="16" cy="16" r="4" fill="#d97757" /></Mark>,
  chatgpt: <Mark><g fill="none" stroke="currentColor" strokeWidth="1.9">
    {[0, 60, 120, 180, 240, 300].map((turn) => <rect key={turn} x="12.5" y="4" width="7" height="13" rx="3.5" transform={`rotate(${turn} 16 16)`} />)}
  </g></Mark>,
  "claude-code": <SquareTerminal />,
  codex: <CodeXml />,
  cursor: <Mark><path d="M16 3 27 9.5v13L16 29 5 22.5v-13Z" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" />
    <path d="M5 9.5h22L16 29Z" fill="currentColor" /></Mark>,
  hermes: <Bot />,
  other: <Plug />,
  gemini: <Mark><defs><linearGradient id="gemini-mark" x1="0" y1="1" x2="1" y2="0">
    <stop offset="0" stopColor="#4285f4" /><stop offset="0.55" stopColor="#9b72cb" /><stop offset="1" stopColor="#d96570" />
  </linearGradient></defs><path d="M16 2c1.6 7.6 6.4 12.4 14 14-7.6 1.6-12.4 6.4-14 14-1.6-7.6-6.4-12.4-14-14C9.6 14.4 14.4 9.6 16 2Z" fill="url(#gemini-mark)" /></Mark>,
};

export default function ToolIcon({ id }: { id: string }) {
  return <span className="tool-icon">{ICONS[id] ?? <Plug />}</span>;
}
