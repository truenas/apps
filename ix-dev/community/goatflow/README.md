# GoatFlow

[GoatFlow](https://goatflow.io) is an open-source support and ticket management platform with an agent UI, customer portal, background task runner, and WASM plugin system, bundled with MariaDB and Valkey.

**Services:** <b>goatflow-backend</b> (main server: agent UI, customer portal, REST API), <b>goatflow-runner</b> (background task processor for queued email, webhooks, and session cleanup), <b>goatflow-customer-fe</b> (optional standalone customer portal), <b>goatflow-caddy</b> (optional TLS reverse proxy when a certificate is selected), <b>mariadb</b>, <b>valkey</b>, and a <b>permissions</b> one-shot chown container for storage datasets.

**Notes:** App containers run as the configured UID/GID (default 1000, matching the image build user). Default ports are 30693 (WebUI) and 30694 (optional Customer Portal). Authentication cookies require HTTPS in production mode: select a TrueNAS certificate in Network Configuration or serve GoatFlow behind an HTTPS reverse proxy. The Application Secure Key must be exactly 64 hex characters (<i>openssl rand -hex 32</i>) and must not be changed after installation. Set <b>Public URL</b> (<i>BASE_URL</i>) so password-reset and customer sign-up emails are sent.
