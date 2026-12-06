import { Info } from "lucide-react";
import { useId, useState } from "react";
import type { PageHelp } from "../content/page-help";

export default function HowItWorks({ help }: { help: PageHelp }) {
  const [expanded, setExpanded] = useState(false);
  const id = useId();
  return <div className="page-help">
    <button type="button" aria-expanded={expanded} aria-controls={id} onClick={() => setExpanded(!expanded)}>
      <Info size={16} aria-hidden="true" /> How it works
    </button>
    <dl id={id} hidden={!expanded} className="help-panel">
      <div><dt>What it does</dt><dd>{help.what}</dd></div>
      <div><dt>How to use it</dt><dd>{help.how}</dd></div>
      <div><dt>What results mean</dt><dd>{help.means}</dd></div>
    </dl>
  </div>;
}
