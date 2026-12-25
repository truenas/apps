# SimpleLogin

[SimpleLogin](https://simplelogin.io) is an open source email alias service that protects your mailbox from spam, phishing and data breaches.

This app runs the SimpleLogin web app, email handler and job runner, with PostgreSQL and a Postfix MTA.
DNS (MX, SPF, DKIM, DMARC) and a reverse proxy with TLS for the web UI must be set up as described in the
[self-hosting guide](https://github.com/simple-login/app#self-hosting).
The DKIM key is generated on first start in the data storage (keys/dkim.pub.key) and its DNS record is printed in the sl-keys container logs.

The published SMTP port only accepts mail for the configured mail domains and never relays, so it is safe to expose to the internet or to point [SES Mail Bridge](https://github.com/sth2258/ses-mail-bridge) at. SimpleLogin sends its mail through an internal port that is never published.
