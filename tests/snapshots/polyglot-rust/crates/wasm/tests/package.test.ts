// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project

// The built npm package in a real browser: it loads its .wasm file and its
// exports return what the TypeScript types say.
import { describe, expect, test } from "vitest";

import init, * as wasm from "../pkg/index.js";

describe("package", () => {
  test("loads its WebAssembly module and reports its version", async () => {
    await init();
    expect(wasm.version()).toMatch(/^\d+\.\d+\.\d+/);
  });
  // >>> hello-agentic:demo

  test("analyze counts a text like the Python package", async () => {
    await init();
    const stats: wasm.Stats = wasm.analyze("The cat and the hat.\nThe end.", 2);
    expect(stats).toEqual({
      words: 7,
      chars: 29,
      lines: 2,
      topWords: [
        ["the", 3],
        ["and", 1],
      ],
    });
  });

  test("rejects negative or non-integer top values", async () => {
    await init();
    expect(() => wasm.analyze("a", -1)).toThrow(/non-negative integer/);
    expect(() => wasm.analyze("a", 1.5)).toThrow(/non-negative integer/);
  });
  // <<< hello-agentic:demo
});
