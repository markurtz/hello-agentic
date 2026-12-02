// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-web-astro project

// A static site in out/, like Next.js's export, so a web app at the repo root
// never empties the root dist/ (packages and release files). WEB_BASE_PATH is the folder it is served from
// (web:deploy sets /template-web-astro/app for GitHub Pages).
import react from "@astrojs/react";
import { defineConfig } from "astro/config";

export default defineConfig({
  base: process.env.WEB_BASE_PATH || "/",
  output: "static",
  outDir: "out",
  trailingSlash: "always",
  integrations: [react()],
});
