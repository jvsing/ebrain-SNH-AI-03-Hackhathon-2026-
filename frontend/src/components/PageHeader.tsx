import type { PageHelp } from "../content/page-help";
import HowItWorks from "./HowItWorks";

type Props = { title: string; badge?: "Read-only" } & (
  { help: PageHelp; purpose?: never } | { purpose: string; help?: never }
);

export default function PageHeader({ title, purpose, badge, help }: Props) {
  return <header className="page-header">
    <div className="actions"><h1>{title}</h1>{badge && <span className="chip">{badge}</span>}</div>
    <p className="muted">{help?.purpose ?? purpose}</p>
    {help && <HowItWorks help={help} />}
  </header>;
}
