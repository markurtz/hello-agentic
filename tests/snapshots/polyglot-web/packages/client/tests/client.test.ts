// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { afterAll, afterEach, beforeAll, describe, expect, test } from "vitest";

import * as api from "../src/index";

const base = "http://api.test";
const server = setupServer();
const client = api.createApiClient(base);

beforeAll(() => server.listen({ onUnhandledFrame: "error" }));
afterEach(() => server.resetHandlers());
afterAll(() => server.close());

describe("createApiClient", () => {
  test("calls the API at its base URL and returns the typed body", async () => {
    server.use(
      http.get(`${base}/health`, () => HttpResponse.json({ status: "ok", version: "1.2.3" })),
    );
    const { data, response } = await api.health({ client });
    expect(response?.status).toBe(200);
    expect(data?.status).toBe("ok");
    expect(data).toEqual({ status: "ok", version: "1.2.3" });
  });

  test("rejects malformed API responses with Valibot runtime validation", async () => {
    server.use(http.get(`${base}/health`, () => HttpResponse.json({ status: 123 })));
    const { data, error, response } = await api.health({ client });
    expect(response?.status).toBe(200);
    expect(data).toBeUndefined();
    expect(error).toBeDefined();
  });

  test("forwards optional client config such as custom headers", async () => {
    const custom = api.createApiClient(base, {
      headers: { "x-client-test": "yes" },
    });
    server.use(
      http.get(`${base}/health`, ({ request }) => {
        expect(request.headers.get("x-client-test")).toBe("yes");
        return HttpResponse.json({ status: "ok", version: "1.2.3" });
      }),
    );
    const { data, response } = await api.health({ client: custom });
    expect(response?.status).toBe(200);
    expect(data?.status).toBe("ok");
  });
});
// >>> hello-agentic:demo

describe("analyses", () => {
  const saved = {
    id: 7,
    text: "the cat",
    top: 5,
    created_at: "2026-01-01T00:00:00Z",
    stats: { words: 2, chars: 7, lines: 1, top_words: [] },
  };

  test("posts a text and reads the saved analysis back by id", async () => {
    server.use(
      http.post(`${base}/analyses`, async ({ request }) => {
        expect(await request.json()).toEqual({ text: "the cat", top: 5 });
        return HttpResponse.json(saved, { status: 201 });
      }),
      http.get(`${base}/analyses/7`, () => HttpResponse.json(saved)),
    );
    const created = await api.createAnalysis({ client, body: { text: "the cat", top: 5 } });
    expect(created.data?.id).toBe(7);
    const read = await api.readAnalysis({ client, path: { analysis_id: 7 } });
    expect(read.data?.stats.words).toBe(2);
  });

  test("returns the error body for a missing analysis", async () => {
    server.use(
      http.get(`${base}/analyses/8`, () =>
        HttpResponse.json({ detail: "analysis not found" }, { status: 404 }),
      ),
    );
    const { data, error, response } = await api.readAnalysis({ client, path: { analysis_id: 8 } });
    expect(response?.status).toBe(404);
    expect(data).toBeUndefined();
    expect(error).toEqual({ detail: "analysis not found" });
  });

  test("validates request bounds before sending an invalid payload", async () => {
    const { data, error, response } = await api.createAnalysis({
      client,
      body: { text: "the cat", top: -1 },
    });
    expect(response).toBeUndefined();
    expect(data).toBeUndefined();
    expect(error).toBeDefined();
  });
});
// <<< hello-agentic:demo
