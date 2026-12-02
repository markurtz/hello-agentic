// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot project
// hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

// The check: render into a real Chromium page (Vitest browser mode, Playwright).
import { expect, test } from "vitest";

import { render } from "./main.ts";

test("the page lists the counts", async () => {
  const root = document.createElement("div");
  document.body.append(root);
  await render(root, "The cat and the hat.\nThe end.");
  expect([...root.querySelectorAll("li")].map((item) => item.textContent)).toEqual([
    "7 words",
    "2 lines",
    "the: 3",
    "and: 1",
  ]);
});
