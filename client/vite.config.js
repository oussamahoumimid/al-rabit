import { defineConfig } from "vite";
import { svelte } from "@sveltejs/vite-plugin-svelte";

export default defineConfig({
  plugins: [svelte()],
  server: {
    host: true, // reachable from your phone on the same Wi-Fi
    port: 5173,
    proxy: {
      // During development, forward realtime traffic to the Python server.
      "/socket.io": { target: "http://localhost:8000", ws: true },
    },
  },
  build: { outDir: "dist" },
});
