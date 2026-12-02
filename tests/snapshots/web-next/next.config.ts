// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-web-next project

// A static export in out/: no server at runtime. WEB_BASE_PATH is the folder it is
// served from (web:deploy sets /hello-agentic-web-next/app for GitHub Pages).
import type { NextConfig } from "next";

const config: NextConfig = {
  output: "export",
  basePath: (process.env.WEB_BASE_PATH ?? "").replace(/\/+$/, ""),
  trailingSlash: true,
  images: { unoptimized: true },
  typedRoutes: true,
};

export default config;
