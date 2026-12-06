import { Info } from "lucide-react";
import { Tooltip } from "radix-ui";
import { useId } from "react";

const descriptions = {
  Confidence: "E-BRAIN’s confidence in the claim based on the qualifying evidence. Open the sources to inspect the evidence.",
  Scope: "The context where a claim applies, such as a particular environment.",
  Valid: "When the claim applies in the real world.",
  Known: "When E-BRAIN held this recorded version.",
  Trust: "The engine’s trust classification for this source.",
  Layer: "Base is the regular value. An override applies during its bounded valid range.",
};

export default function Hint({ term }: { term: keyof typeof descriptions }) {
  const id = useId();
  return <Tooltip.Provider delayDuration={250}>
    <span className="sr-only" id={id}>{descriptions[term]}</span>
    <Tooltip.Root>
      <Tooltip.Trigger asChild>
        <button type="button" className="hint" aria-label={`About ${term.toLowerCase()}`} aria-describedby={id}>
          <Info size={16} aria-hidden="true" />
        </button>
      </Tooltip.Trigger>
      <Tooltip.Portal>
        <Tooltip.Content sideOffset={7} className="hint-content">{descriptions[term]}</Tooltip.Content>
      </Tooltip.Portal>
    </Tooltip.Root>
  </Tooltip.Provider>;
}
