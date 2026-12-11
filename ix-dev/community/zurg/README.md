# zurg

[zurg](https://zurg.debridmediamanager.com/) serves a Real-Debrid library as a WebDAV folder,
with a dashboard to manage it. Plex, Jellyfin, Emby and Infuse read the folder like a normal drive, while
the files stay on Real-Debrid and stream when played.

The Real-Debrid token seeds zurg's config.yml on the first start. zurg's other settings, a token
changed later and an optional WebDAV login are in that file, also on the dashboard's Config page.
To give a media server a folder to scan, mount the WebDAV folder (/dav/) with rclone.
zurg is free, closed-source software.

<!-- x-readme:warnings:start -->

**!!! WARNING !!!**

This application can be granted additional elevated permissions beyond standard containerization protections, depending on the configuration. Use at your own risk.

The following additional privileges may be enabled from installing this application:

• Host Networking

<!-- x-readme:warnings:end -->
