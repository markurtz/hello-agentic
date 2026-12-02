// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project

// The built npm package in Node: the "node" entrypoint loads index_bg.wasm
// from disk, init() is a safe no-op, and exports match the browser build.
import assert from "node:assert/strict";
import { describe, test } from "node:test";

import init, * as wasm from "../pkg/node.js";

describe("node entrypoint", () => {
  test("reports its version without needing init() and keeps init() idempotent", async () => {
    assert.match(wasm.version(), /^\d+\.\d+\.\d+/);
    await init();
    assert.match(wasm.version(), /^\d+\.\d+\.\d+/);
  });
  // >>> hello-agentic:demo

  test("analyze counts a text and rejects invalid top values", () => {
    assert.deepEqual(wasm.analyze("The cat and the hat.\nThe end.", 2), {
      words: 7,
      chars: 29,
      lines: 2,
      topWords: [
        ["the", 3],
        ["and", 1],
      ],
    });
    assert.throws(() => wasm.analyze("a", -1), /non-negative integer/);
  });
  // <<< hello-agentic:demo
});
