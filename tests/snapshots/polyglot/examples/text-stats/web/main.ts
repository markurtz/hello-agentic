// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
// template:demo-file: `mise run template:strip` removes this file.

// Show a text's statistics in a page with the WebAssembly package.
import init, { analyze } from "@markurtz/template-polyglot";

/** Analyze `text` and list its counts in `root`. */
export async function render(root: HTMLElement, text: string): Promise<void> {
  await init();
  const stats = analyze(text, 2);
  const list = document.createElement("ul");
  for (const line of [
    `${stats.words} words`,
    `${stats.lines} lines`,
    ...stats.topWords.map(([word, count]) => `${word}: ${count}`),
  ]) {
    const item = document.createElement("li");
    item.textContent = line;
    list.append(item);
  }
  root.replaceChildren(list);
}
