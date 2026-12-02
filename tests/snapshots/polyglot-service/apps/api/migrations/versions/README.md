<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-polyglot-service project
-->

# Migrations

One file per schema change, written by `mise run db:revision "<what it does>"` from the
models in `template_polyglot_service_api.db` and applied with `mise run db:upgrade`. Review each
generated file before committing it; `db:lint` fails when the models and these files
disagree.
