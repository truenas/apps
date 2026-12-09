# zurg

[zurg](https://github.com/debridmediamanager/zurg-public) serves a Real-Debrid library as a WebDAV folder,
with a dashboard to manage it. Plex, Jellyfin, Emby and Infuse read the folder like a normal drive, while
the files stay on Real-Debrid and stream when played.

With **Mount the Library** enabled, rclone mounts the library on a host path, so other apps on this system
(Plex, Jellyfin) can add it as a library folder: give them the same host path as additional storage, and start them
after zurg, so the mount is already in place when they start (restart them after zurg restarts).
zurg is free, closed-source software.
