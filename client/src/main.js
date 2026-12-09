import { mount } from "svelte";
// Self-hosted Arabic fonts (no request to Google): Tajawal for text, Lalezar for titles.
import "@fontsource/tajawal/400.css";
import "@fontsource/tajawal/700.css";
import "@fontsource/tajawal/800.css";
import "@fontsource/lalezar/400.css";
import "./styles/global.css";
import App from "./App.svelte";

mount(App, { target: document.getElementById("app") });

// Installable app (PWA). Only in production builds, so development is never cached.
if ("serviceWorker" in navigator && import.meta.env.PROD) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}
