// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

// template:demo-file: `mise run template:strip` removes this file.
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createApiClient } from "@markurtz/template-polyglot-client";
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

  test("has no Save button without an API", () => {
    render(<TextStats client={undefined} />);
    expect(screen.queryByRole("button", { name: "Save" })).not.toBeInTheDocument();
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
});
