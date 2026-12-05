import { readFile } from "node:fs/promises";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig, type Plugin } from "vite";

function memoryMesh(): Plugin {
  const files = new URL("../ebrain/web/mesh/frontend/", import.meta.url);
  return {
    name: "ebrain-memory-mesh",
    resolveId(id) {
      if (id === "virtual:memory-mesh" || id === "virtual:memory-mesh-css") return `\0${id}`;
    },
    async load(id) {
      if (id === "\0virtual:memory-mesh-css") {
        const css = await readFile(new URL("mesh.css", files), "utf8");
        return `export default ${JSON.stringify(css)};`;
      }
      if (id === "\0virtual:memory-mesh") {
        const sources = await Promise.all(["scene.js", "mesh.js"].map((file) => readFile(new URL(file, files), "utf8")));
        return sources.join("\n");
      }
    },
  };
}

export default defineConfig(({ command, mode }) => ({
  base: command === "build" && mode !== "harness" ? "/ui-assets/" : "/",
  plugins: [react(), tailwindcss(), memoryMesh()],
  build: mode === "harness" ? { outDir: "dist-test", rollupOptions: { input: "harness.html" } } : undefined,
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: Object.fromEntries(
      ["/api", "/auth", "/dev", "/download", "/connect.ps1", "/connect.sh"].map((path) => [
        path, "http://127.0.0.1:8000",
      ]),
    ),
  },
}));
