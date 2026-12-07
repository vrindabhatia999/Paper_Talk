import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  css: { postcss: { plugins: [] } }, // inline empty config: Vite stops searching parent folders for one
  server: { port: 5173 },
});
