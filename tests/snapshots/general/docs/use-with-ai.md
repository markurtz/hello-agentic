---
title: "Use with AI"
description: "Point a coding agent or chat assistant at the template-apache2.0 docs."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
-->

# Use with AI

These docs are written to be read by people and by language models alike.

## llms.txt

[`llms.txt`](https://markurtz.github.io/template-apache2.0/latest/llms.txt) lists every page with a one-line description, and [`llms-full.txt`](https://markurtz.github.io/template-apache2.0/latest/llms-full.txt) holds the whole site as one Markdown file. Paste either link into a chat, or give it to an agent as context. Only the `latest` and `dev` versions publish them, so an agent always reads the current docs.

## Copy a Page as Markdown

Every page has a copy button next to its title, which copies the page's Markdown source. The same Markdown is published next to each page: add `index.md` to a page's address.

## Connect an MCP Server

[GitMCP](https://gitmcp.io) serves any public GitHub repository as an MCP server, with no setup or account. Add this server to your agent's MCP settings:

```text
https://gitmcp.io/markurtz/template-apache2.0
```

To give every agent working in this repository the same server, uncomment the `gitmcp` entry in [`.config/agents.toml`](https://github.com/markurtz/template-apache2.0/blob/main/.config/agents.toml) and run `mise run agents:gen`.

## Agent Skills

The repository ships skills for coding agents in [`.agents/skills/`](https://github.com/markurtz/template-apache2.0/tree/main/.agents/skills), such as writing docs pages in the house style. [Working with agents](community/agents/index.md) lists them and the agent providers this repository supports.
