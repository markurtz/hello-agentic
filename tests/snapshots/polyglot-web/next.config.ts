// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

// A static export in out/: no server at runtime. WEB_BASE_PATH is the folder it is
// served from (web:deploy sets /hello-agentic-polyglot-web/app for GitHub Pages).
// WEB_API_URL, the API the site calls, is fixed at build time; unset, it has none.
import type { NextConfig } from "next";

const config: NextConfig = {
  output: "export",
  basePath: (process.env.WEB_BASE_PATH ?? "").replace(/\/+$/, ""),
  trailingSlash: true,
  images: { unoptimized: true },
  typedRoutes: true,
  env: { WEB_API_URL: process.env.WEB_API_URL ?? "" },
};

export default config;
