import "@fontsource/public-sans/400.css";
import "@fontsource/public-sans/500.css";
import "@fontsource/public-sans/600.css";
import "@fontsource/jetbrains-mono/400.css";
import "@vue-flow/core/dist/style.css";
import "@vue-flow/core/dist/theme-default.css";
import "@vue-flow/controls/dist/style.css";
import "@vue-flow/minimap/dist/style.css";
import "./styles/tokens.css";
import "./styles/base.css";

import { createPinia } from "pinia";
import { createApp } from "vue";

import App from "./App.vue";

import { spatialKey, type SpatialTools } from "./spatial";
import type { Transport } from "./api/transport";

/** Mount one isolated composition session. A Studio host supplies the spatial tools. */
export function mountBuilder(
  target: Element | string,
  options: {
    transport?: Transport;
    spatial?: SpatialTools;
  } = {},
) {
  const app = createApp(App, { transport: options.transport }).use(createPinia());
  if (options.spatial) app.provide(spatialKey, options.spatial);
  app.mount(target);
  return app;
}
