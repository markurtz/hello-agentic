// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

import { health } from "@markurtz/hello-agentic-polyglot-web-client";
import { http, HttpResponse } from "msw";
import { describe, expect, test } from "vitest";

import { apiClient, apiUrl } from "../src/lib/api";
import { server } from "./setup";

describe("apiClient", () => {
  test("returns undefined when no URL is configured", () => {
    expect(apiClient("")).toBeUndefined();
    expect(Boolean(apiClient())).toBe(apiUrl !== "");
  });

  test("builds a client against the provided base URL", async () => {
    server.use(
      http.get("http://api.test/health", () =>
        HttpResponse.json({ status: "ok", version: "0.0.0" }),
      ),
    );
    const client = apiClient("http://api.test");
    expect(client).toBeDefined();
    if (!client) throw new Error("expected client");
    const { data } = await health({ client });
    expect(data).toEqual({ status: "ok", version: "0.0.0" });
  });
});
