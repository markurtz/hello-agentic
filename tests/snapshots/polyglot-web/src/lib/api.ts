// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

/**
 * The API the site calls, fixed when it is built.
 *
 * @packageDocumentation
 */
import { type Client, createApiClient } from "@markurtz/hello-agentic-polyglot-web-client";

/** The API's origin from `WEB_API_URL` at build time, or `""` when the site has no API. */
export const apiUrl: string = process.env.WEB_API_URL ?? "";

/**
 * A client for the API, or `undefined` when the site was built without one.
 *
 * @param url - The API's origin; defaults to {@link apiUrl}.
 * @returns The client to pass to each operation as `{ client }`.
 */
export function apiClient(url: string = apiUrl): Client | undefined {
  return url ? createApiClient(url) : undefined;
}
