declare module "virtual:memory-mesh" {
  type MeshData = { graph: string; height: number; find: string | null; detail: string | null };
  export default function memoryMesh(options: {
    data: MeshData;
    parentElement: ShadowRoot;
    setTriggerValue: (name: string, value: unknown) => void;
  }): (() => void) | undefined;
}

declare module "virtual:memory-mesh-css" {
  const css: string;
  export default css;
}
