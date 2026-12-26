# upbrr

upbrr is an open-source, self-hosted application for preparing, reviewing, and submitting releases to private trackers.

**Features**

Metadata lookup and release-name preparation.<br>
Tracker selection and duplicate checking.<br>
Screenshot generation and image hosting.<br>
Tracker-specific descriptions and upload previews.<br>
Torrent-client integration.<br>
Web UI and CLI workflows.

**Storage**

**/config:** Persistent application configuration and SQLite database.<br>
**/data:** Media and torrent files used during release preparation.

Additional storage mounts can be configured through the TrueNAS application installation form.

**Networking**

upbrr listens internally on TCP port 7480. The TrueNAS host port is configurable during installation.

**Permissions**

By default, the application runs as the TrueNAS apps user and group (UID/GID 568).

The configured user must have appropriate permissions to access the mounted storage.

**Documentation**

https://upbrr.com/docs/getting-started/installation/

**Source**

https://github.com/autobrr/upbrr
