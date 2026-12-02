// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

import type { Metadata } from "next";
import Link from "next/link";

import { site } from "../lib/site";

export const metadata: Metadata = {
  title: `Not found · ${site.name}`,
  robots: { index: false },
};

/** The page for any missing path: Next.js writes it as 404.html, which GitHub Pages serves. */
export default function NotFound() {
  return (
    <>
      <h1>Page not found</h1>
      <p>
        <Link href="/">Back to {site.name}</Link>
      </p>
    </>
  );
}
