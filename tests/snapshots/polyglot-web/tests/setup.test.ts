// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

import { describe, expect, test } from "vitest";

describe("test setup", () => {
  test("blocks requests that have no MSW handler", async () => {
    await expect(fetch("https://example.com/")).rejects.toThrow(TypeError);
  });
});
