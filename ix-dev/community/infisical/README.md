# Infisical

[Infisical](https://github.com/Infisical/infisical) is an open-source platform for securing secrets, certificates, access and AI agents.

The first account created after install becomes the instance admin.

Over plain HTTP the browser blocks some features, such as copy to clipboard and passkeys.
Select a certificate to serve Infisical over HTTPS, and set the Site URL to the matching https:// address.

Keep a copy of the Encryption Key outside of Infisical. Stored secrets cannot be decrypted without it.

Optional settings, such as SMTP for invites and password resets or TELEMETRY_ENABLED=false, can be set with Additional Environment Variables.
See the [configuration reference](https://infisical.com/docs/self-hosting/configuration/envars).
