// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

// Hey API writes src/generated/ from the API's committed schema: request and
// response types, Valibot schemas, a fetch client and validated operations (contract:gen).
import { defineConfig } from "@hey-api/openapi-ts";

export default defineConfig({
  input: "../../apps/api/openapi.json",
  output: { path: "src/generated", importFileExtension: ".js" },
  plugins: [
    "@hey-api/client-fetch",
    "@hey-api/typescript",
    "valibot",
    { name: "@hey-api/sdk", validator: true },
  ],
});
