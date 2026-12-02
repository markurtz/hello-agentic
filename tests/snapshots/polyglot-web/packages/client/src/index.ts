// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

/**
 * Typed client for the hello-agentic-polyglot-web API.
 *
 * Every operation in `apps/api/openapi.json` is a function here, named after the
 * route's Python function: `health({ client })` calls `GET /health`. The code in
 * `generated/` is written by `mise run contract:gen`; never edit it by hand.
 *
 * @packageDocumentation
 */
import { type Client, type Config, createClient } from "./generated/client/index.js";

export type { Client, Config } from "./generated/client/index.js";
export * from "./generated/sdk.gen.js";
export type * from "./generated/types.gen.js";
export * from "./generated/valibot.gen.js";

/**
 * A client for the API served at `baseUrl`.
 *
 * @param baseUrl - The API's origin, such as `http://127.0.0.1:8000`.
 * @param options - Optional client configuration such as custom headers or fetch.
 * @returns A client to pass to each operation as `{ client }`.
 */
export function createApiClient(
  baseUrl: string,
  options?: Omit<Config, "baseUrl">,
): Client {
  return createClient({ ...options, baseUrl });
}
