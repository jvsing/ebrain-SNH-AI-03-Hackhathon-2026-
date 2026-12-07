import { Link } from "react-router";
import { isActive, useImports } from "./use-imports";

export default function Reminder() {
  const { imports } = useImports();
  const waiting = imports.data?.items.find(isActive);
  if (!waiting) return null;
  const what = waiting.status === "READY" ? "1 import is waiting for your review." : "1 import is waiting for your agent.";
  return <p className="notice">{what} <Link to="/import">Open Import</Link></p>;
}
