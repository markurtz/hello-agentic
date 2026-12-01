// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project

import Link from "next/link";

import { site } from "../lib/site";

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
