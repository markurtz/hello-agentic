// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

// hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createApiClient } from "@markurtz/hello-agentic-polyglot-web-client";
import { http, HttpResponse } from "msw";
import { afterEach, describe, expect, test } from "vitest";

import { TextStats } from "../src/components/TextStats";
import { server } from "./setup";

describe("TextStats", () => {
  test("updates the counts as the text changes", async () => {
    const user = userEvent.setup();
    render(<TextStats />);
    expect(screen.getByTestId("words")).toHaveTextContent("0");
    await user.type(screen.getByLabelText("Text to analyze"), "the cat and the hat");
    expect(screen.getByTestId("words")).toHaveTextContent("5");
    expect(screen.getByRole("list", { name: "Most common words" })).toHaveTextContent("the: 2");
  });
});

const base = "http://api.test";

/** A saved analysis as the API returns it. */
function saved(id: number, text: string) {
  return {
    id,
    text,
    top: 5,
    created_at: "2026-01-01T00:00:00Z",
    stats: { words: 2, chars: text.length, lines: 1, top_words: [] },
  };
}

describe("TextStats with an API", () => {
  afterEach(() => window.history.replaceState(null, "", "/"));

  test("has no Save button or status output without an API", () => {
    render(<TextStats client={undefined} />);
    expect(screen.queryByRole("button", { name: "Save" })).not.toBeInTheDocument();
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  test("saves the text and puts the analysis id in the address", async () => {
    server.use(
      http.post(`${base}/analyses`, async ({ request }) => {
        const body = (await request.json()) as { text: string };
        return HttpResponse.json(saved(7, body.text), { status: 201 });
      }),
    );
    const user = userEvent.setup();
    render(<TextStats client={createApiClient(base)} />);
    await user.type(screen.getByLabelText("Text to analyze"), "the cat");
    await user.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByText("Saved as analysis 7")).toHaveRole("status");
    expect(window.location.search).toBe("?analysis=7");
  });

  test("loads the analysis named in the address", async () => {
    server.use(http.get(`${base}/analyses/3`, () => HttpResponse.json(saved(3, "a saved text"))));
    window.history.replaceState(null, "", "/?analysis=3");
    render(<TextStats client={createApiClient(base)} />);
    expect(await screen.findByDisplayValue("a saved text")).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Loaded analysis 3");
  });

  test("ignores invalid, zero, and out-of-range int32 analysis ids", () => {
    for (const bad of ["0", "-1", "abc", "2147483648", "9007199254740992"]) {
      window.history.replaceState(null, "", `/?analysis=${bad}`);
      const { unmount } = render(<TextStats client={createApiClient(base)} />);
      expect(screen.getByRole("status")).toHaveTextContent("");
      unmount();
    }
  });

  test("reports distinct status messages for 404, 413, and 500 API errors", async () => {
    server.use(
      http.get(`${base}/analyses/9`, () =>
        HttpResponse.json({ detail: "not found" }, { status: 404 }),
      ),
      http.get(`${base}/analyses/10`, () => HttpResponse.json({ detail: "boom" }, { status: 500 })),
      http.post(`${base}/analyses`, () =>
        HttpResponse.json({ detail: "too large" }, { status: 413 }),
      ),
    );
    window.history.replaceState(null, "", "/?analysis=9");
    const first = render(<TextStats client={createApiClient(base)} />);
    expect(await screen.findByText("No saved analysis 9")).toHaveRole("status");
    first.unmount();

    window.history.replaceState(null, "", "/?analysis=10");
    const second = render(<TextStats client={createApiClient(base)} />);
    expect(await screen.findByText("Loading failed (500)")).toHaveRole("status");
    second.unmount();

    window.history.replaceState(null, "", "/");
    const user = userEvent.setup();
    render(<TextStats client={createApiClient(base)} />);
    await user.click(screen.getByRole("button", { name: "Save" }));
    expect(await screen.findByText("Text is too large to save")).toHaveRole("status");
  });

  test("disables Save while in flight and aborts pending load on unmount", async () => {
    let calls = 0;
    let releaseSave!: () => void;
    const saveGate = new Promise<void>((resolve) => {
      releaseSave = resolve;
    });
    let aborted = false;
    let releaseLoad!: () => void;
    const loadGate = new Promise<void>((resolve) => {
      releaseLoad = resolve;
    });
    let loadStarted!: () => void;
    const loadRequested = new Promise<void>((resolve) => {
      loadStarted = resolve;
    });

    server.use(
      http.get(`${base}/analyses/5`, async ({ request }) => {
        loadStarted();
        request.signal.addEventListener("abort", () => {
          aborted = true;
          releaseLoad();
        });
        await loadGate;
        return HttpResponse.json(saved(5, "late"));
      }),
      http.post(`${base}/analyses`, async () => {
        calls += 1;
        await saveGate;
        return HttpResponse.json(saved(8, "locked"), { status: 201 });
      }),
    );

    window.history.replaceState(null, "", "/?analysis=5");
    const loaded = render(<TextStats client={createApiClient(base)} />);
    // Unmount only once the load is in flight, so there is a request to abort.
    await loadRequested;
    loaded.unmount();
    await waitFor(() => expect(aborted).toBe(true));

    window.history.replaceState(null, "", "/");
    const user = userEvent.setup();
    render(<TextStats client={createApiClient(base)} />);
    const button = screen.getByRole("button", { name: "Save" });
    await user.click(button);
    expect(button).toBeDisabled();
    await user.click(button);
    expect(calls).toBe(1);
    releaseSave();
    expect(await screen.findByText("Saved as analysis 8")).toHaveRole("status");
    expect(button).toBeEnabled();
  });
});
