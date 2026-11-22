// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

import { AxeBuilder } from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

import site from "../src/site.json" with { type: "json" };

test("the home page renders with no accessibility violations", async ({ page }) => {
  await page.goto("./");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(site.name);
  const results = await new AxeBuilder({ page }).analyze();
  expect(results.violations).toEqual([]);
});
// >>> template:demo

test("the text statistics update as you type", async ({ page }) => {
  await page.goto("./");
  const text = page.getByLabel("Text to analyze");
  await text.fill("the cat and the hat");
  await expect(page.getByTestId("words")).toHaveText("5");
  await expect(page.getByRole("list", { name: "Most common words" })).toContainText("the: 2");
});
// <<< template:demo
