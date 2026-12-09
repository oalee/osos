import { defineConfig } from "vite";
import preact from "@preact/preset-vite";

// Served at /explore/ (static hosting; routes are hash routes, so reload and deep links always work).
export default defineConfig({
  base: "/explore/",
  plugins: [preact()],
  build: { outDir: "dist", emptyOutDir: true, target: "es2020" },
});
