# TrueNAS Lyrics Downloader

[TrueNAS Lyrics Downloader](https://github.com/amitbrown21/truenas-lyrics-downloader) scans a music library and saves synced .lrc lyrics next to every track that is missing them, on a schedule. It is built on the headless engine of [synced-lyrics-downloader](https://github.com/amitbrown21/synced-lyrics-downloader).

It runs a scan immediately at start, then every **Scan Interval** hours, and skips tracks that already have lyrics. Lyrics come from Lrclib, Musixmatch, Megalobiz and NetEase, in that order, and are written as Track Name.lrc beside each .mp3 or .flac file. A web console shows the last scan receipt, each track's lyric state, the live log, settings and on-demand fetches.

Set **Music Storage** to your music library (choose **Host Path** and point it at the existing music dataset) and set **User ID** and **Group ID** to the owner of that dataset, so the written files keep the right owner. **Data Storage** keeps console-saved settings. **Parallel Lookups** controls how many tracks are checked at once: 4 is quick, 1 checks one track at a time and is slower. Set **Web UI Token** to require a password on the console, and leave it empty only on a trusted LAN.

<!-- x-readme:warnings:start -->

**!!! WARNING !!!**

This application can be granted additional elevated permissions beyond standard containerization protections, depending on the configuration. Use at your own risk.

The following additional privileges may be enabled from installing this application:

• Host Networking

<!-- x-readme:warnings:end -->
