<!--
SPDX-License-Identifier: Apache-2.0
SPDX-FileCopyrightText: Copyright contributors to the template-apache2.0 project
-->

# Configuration

mise loads a gitignored `.env` file for every task. Copy `.env.example` to `.env` and set the keys you need; CI sets the same keys from repository variables or secrets. This table is generated from [`.env.example`](https://github.com/markurtz/template-apache2.0/blob/main/.env.example) at build time.

{{ env_reference() }}
