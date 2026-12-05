import { useState } from "react";

export default function CodeBlock({ text, label }: { text: string; label?: string }) {
  const [result, setResult] = useState("");
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setResult("Copied.");
    } catch {
      setResult("Select and copy the text manually.");
    }
  }
  return <div className="code-block">
    <pre><code>{text}</code></pre>
    <button type="button" aria-label={label ? `Copy ${label}` : "Copy"} onClick={() => void copy()}>Copy</button>
    <span role="status" className="copy-feedback">{result}</span>
  </div>;
}
