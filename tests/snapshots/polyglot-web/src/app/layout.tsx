// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: Copyright contributors to the hello-agentic-polyglot-web project

import type { Metadata } from "next";
import type { ReactNode } from "react";

import { site } from "../lib/site";
import "./globals.css";

export const metadata: Metadata = {
  title: site.name,
  description: site.description,
  referrer: "strict-origin-when-cross-origin",
};

/** The root layout: every page renders inside it. */
export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <main>{children}</main>
      </body>
    </html>
  );
}
