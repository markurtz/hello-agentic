---
# template:demo-file: `mise run template:strip` removes this file.
title: "Text Statistics"
description: "How template-polyglot turns a text into word, character and line counts."
---

<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# Text Statistics

## Overview

`analyze` reads a text once and returns a `Stats` model: the number of words, characters and lines, and the most common words with their counts.

## How It Works

```mermaid
flowchart LR
    source["File or URL"] --> read["read_source"]
    read --> text["Text"]
    text --> words["Split into words<br/>(letters, digits, _ and ')"]
    words --> count["Count, case-insensitive"]
    count --> rank["Rank: most common first,<br/>ties alphabetical"]
    rank --> stats["Stats"]
```

- **Words** are runs of letters, digits, underscores and apostrophes, so `don't` is one word and `e-mail` is two.
- **Case** is ignored when counting: `The` and `the` are the same word.
- **Ties** are broken alphabetically, so the result is the same on every run.

## Trade-offs

A regular expression is fast and has no dependencies, but it knows nothing about languages: it does not stem (`fish` and `fishes` are different words) and treats every non-word character as a separator.

## Related

- [Count the words in a file](../guides/count-words.md)
<!-- api-autonav writes the Python API pages at build time. -->
<!-- rumdl-disable MD057 -->
- [`analyze` in the Python API](../reference/python/template_polyglot/index.md)
<!-- rumdl-enable MD057 -->
