import type { ReactNode } from "react";

export default function Disclosure({ title, children, defaultOpen, onToggle }: {
  title: string; children: ReactNode; defaultOpen?: boolean; onToggle?: (open: boolean) => void;
}) {
  return <details className="disclosure" open={defaultOpen}
    onToggle={onToggle && ((event) => onToggle(event.currentTarget.open))}>
    <summary>{title}</summary>
    <div className="disclosure-content">{children}</div>
  </details>;
}
