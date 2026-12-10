# rex

[rex](https://rex.debridmediamanager.com/) is a media server that owns no files. It shows movies and shows to the
Plex apps as a normal server, and when you press play it streams the file from where it lives: a debrid service,
a Usenet provider or any web server. Nothing is downloaded first and nothing is scanned.

With **Internet Archive Films** enabled, rex-addons runs beside rex and brings public domain films from the
Internet Archive about 10 minutes after the first start. Any source that speaks rex's feed can add more.

rex uses port 32400 on host networking, so it cannot run beside the Plex app. It serves no Plex app until it is
claimed: the Web UI page explains how. Claiming is at your own risk, since rex is not made by Plex, so use a fresh
free Plex account made for rex and share the server with your own account. Setup and FAQ:
https://notes.debridmediamanager.com/rex/

rex is source-available and free for noncommercial use; rex-addons is MIT licensed.
