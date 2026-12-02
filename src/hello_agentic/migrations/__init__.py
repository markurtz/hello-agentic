# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: Copyright contributors to the markurtz/hello-agentic project

"""
Migrations: idempotent steps that bring existing repos up to the template.

``steps`` holds the changes, ``run.py`` is the entry point copier's
``_migrations`` call during ``copier update``, and ``hello-agentic:adopt`` calls the
same steps while adopting a repo. Everything here uses only the standard
library, because copier runs it with its own Python.
"""
