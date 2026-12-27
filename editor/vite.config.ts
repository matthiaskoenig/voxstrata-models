import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vitest/config";

// `npm run dev` proxies the service of `python -m voxstrata_models.compose serve`.
const service = process.env.VOXSTRATA_COMPOSE_URL ?? "http://127.0.0.1:8765";

export default defineConfig({
  plugins: [vue()],
  base: "./",
  server: {
    proxy: {
      "/rpc": { target: service, changeOrigin: false },
      "/studio/": { target: service, changeOrigin: false },
    },
  },
  build: { outDir: "dist", emptyOutDir: true, chunkSizeWarningLimit: 1024 },
  test: { environment: "jsdom", include: ["src/**/*.test.ts"] },
});
