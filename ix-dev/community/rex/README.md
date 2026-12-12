# rex

[rex](https://rex.debridmediamanager.com/) is a media server that owns no files. It shows movies and shows to the
Plex apps as a normal server, and when you press play it streams the file from where it lives: a debrid service,
a Usenet provider or any web server. Nothing is downloaded first and nothing is scanned.

With Internet Archive Films enabled, rex-addons runs beside rex and brings public domain films
from the Internet Archive about 10 minutes after the first start. Any source that speaks rex's feed can add more.

On a container network, set LAN Address to the address Plex apps on your network reach rex at, such as
http://192.168.1.10:30664 (this system's IP and the rex Port). With Host Network, rex listens on the rex Port
directly, which must differ from a Plex Media Server's 32400 on this system; Plex apps then also find rex by LAN
discovery.

rex serves no Plex app until it is claimed. Claiming is at your own risk, since rex is not made by Plex, so use a
fresh free Plex account made for rex and share the server with your own account. Copy a claim code from
https://www.plex.tv/claim and, from this system's shell, run
curl -X POST "http://localhost:30664/myplex/claim?token=claim-xxxx" with your rex Port. Setup and FAQ:
https://notes.debridmediamanager.com/rex/

rex is source-available and free for noncommercial use; rex-addons is MIT licensed.

<!-- x-readme:warnings:start -->

**!!! WARNING !!!**

This application can be granted additional elevated permissions beyond standard containerization protections, depending on the configuration. Use at your own risk.

The following additional privileges may be enabled from installing this application:

• Host Networking

<!-- x-readme:warnings:end -->
