# BookFetch

BookFetch is a self-hosted application for organizing authorized book downloads and exporting EPUB, CBZ and audio files.

Use a new empty data location for the initial installation. The app creates its SQLite database there. Open the Web UI and obtain the one-time setup code through the app container's interactive shell using:

**python -m server.admin setup-code**

OAuth Client ID, optional Client Secret and optional Callback URL can be configured through the installation form. All default to empty; configure only a client you are permitted to use. The secret field is masked in the form, but values can be visible to administrators in container configuration. Store account access tokens only in the application; do not enter them in the installer or publish credentials. The default storage is TrueNAS-managed ixVolume. For important data or integration with other apps, select an existing dedicated Host Path and configure writable permissions before installation. The permission helper only initializes managed ixVolume roots; it does not change host path permissions.

Do not expose HTTP directly to the internet. Use a trusted network or HTTPS reverse proxy. Export is disabled by default.

This catalog app packages BookFetch 2.1.0, pinned to the verified published image digest. The Web UI supports English and Russian; select EN or RU during initial setup, at sign-in or in the workspace header. The preference is stored in the browser. For an existing installation, back up application data and retain the same storage mappings, runtime user/group and OAuth configuration during an update. Do not initialize a new database when upgrading.

Use only sources and content you are authorized to access and copy. The container requires no GPU or privileged access for normal operation.
