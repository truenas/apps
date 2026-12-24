# MASHINA

[MASHINA](https://kosavan.github.io/mashina/) tracks fuel, vehicle maintenance and costs on your own server. Drivers can record expenses offline and sync later.

**First sign-in**

Open the shell of the **mashina** container and run **/app/.venv/bin/python -m backend.cli create-admin** once. Enter a username and a password of at least 12 characters. Open the Web UI to sign in.

Use local storage writable by UID and GID 10001. The data volume contains the database, attachments and backups. Keep the same data volume and browser origin when upgrading. Follow the [backup and recovery guide](https://github.com/kosavan/mashina/blob/main/docs/updating.md) before changing versions.

For remote access, configure an HTTPS reverse proxy and set Public Origin to the exact HTTPS URL. Use that address to sign in.
