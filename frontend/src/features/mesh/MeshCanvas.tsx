import { useLayoutEffect, useRef } from "react";
import memoryMesh from "virtual:memory-mesh";
import meshCss from "virtual:memory-mesh-css";
import { privateDataVersion } from "../../lib/session";
import { meshHeight } from "./view-model";

export default function MeshCanvas({ graph, find = null, detail = null, height = 640, onEvent }: {
  graph: string;
  find?: string | null;
  detail?: string | null;
  height?: number;
  onEvent: (name: string, value: unknown) => void;
}) {
  const host = useRef<HTMLDivElement>(null);
  const cleanup = useRef<(() => void) | undefined>(undefined);
  const event = useRef(onEvent);

  useLayoutEffect(() => { event.current = onEvent; }, [onEvent]);

  useLayoutEffect(() => {
    const node = host.current!;
    const shadow = node.shadowRoot ?? node.attachShadow({ mode: "open" });
    const mountedVersion = privateDataVersion;
    const style = document.createElement("style");
    style.textContent = meshCss;
    shadow.replaceChildren(style);
    return () => {
      cleanup.current?.();
      cleanup.current = undefined;
      if (mountedVersion !== privateDataVersion) delete window.__ebrainMeshMemory;
      shadow.replaceChildren();
    };
  }, []);

  useLayoutEffect(() => {
    const shadow = host.current?.shadowRoot;
    if (!shadow) return;
    cleanup.current = memoryMesh({
      data: { graph, find, detail, height: meshHeight(height) },
      parentElement: shadow,
      setTriggerValue: (name, value) => event.current(name, value),
    });
  }, [graph, find, detail, height]);

  return <div className="mesh-host" data-testid="ebrain-mesh-host" ref={host} />;
}
