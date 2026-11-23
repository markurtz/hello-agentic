<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot project
-->

# Accessibility of template-polyglot

This page states what template-polyglot commits to on accessibility, what we know falls short, and how to report a barrier.

## Our Commitment

We want everyone to be able to use template-polyglot and take part in its community, including people who use assistive technology. We aim for [WCAG 2.2](https://www.w3.org/TR/WCAG22/) level AA wherever it applies:

- **Repository and community:** issue forms with plain labels, Markdown that renders as accessible HTML on GitHub, and alt text on images in the README and docs.
- **Documentation site:** semantic headings, text alternatives for images and diagrams, keyboard navigation, light and dark color schemes with sufficient contrast, and no information carried by color alone.
- **Web app:** keyboard access to every control, visible focus, labelled form fields, and landmarks and headings that screen readers can navigate.
- **Desktop app:** the platform's accessibility APIs through the webview, keyboard access to every control, and respect for the system's text size, contrast and reduced-motion settings.
- **Command line:** plain-text output that screen readers can read, `NO_COLOR` support, and no information carried by color or animation alone.

## Known Limitations

<!-- List the barriers you know of and the plan for each. Remove this comment when there are none. -->

None are known. If you find one, please tell us.

## Reporting a Barrier

Open an issue with the Bug Report form on the [issue tracker](https://github.com/markurtz/template-polyglot/issues/new/choose) and start the title with "Accessibility:". Say what you were trying to do, what got in the way, and the assistive technology, browser or terminal you use. If you prefer not to report in public, contact a maintainer listed in [MAINTAINERS.md](MAINTAINERS.md).

We treat accessibility barriers as bugs, and aim to respond within the first-response time in [CONTRIBUTING.md](CONTRIBUTING.md).
