// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-rust project
// hello-agentic:demo-file: `mise run hello-agentic:strip` removes this file.

// Count a text with the WebAssembly package in Node, and check the counts.
import { strict as assert } from "node:assert";

import { analyze } from "@markurtz/hello-agentic-polyglot-rust";

const stats = analyze("The cat and the hat.\nThe end.", 2);
console.log(`${stats.words} words, ${stats.chars} characters, ${stats.lines} lines`);
for (const [word, count] of stats.topWords) {
  console.log(`${String(count).padStart(3)}  ${word}`);
}
assert.deepEqual(stats, {
  words: 7,
  chars: 29,
  lines: 2,
  topWords: [
    ["the", 3],
    ["and", 1],
  ],
});
