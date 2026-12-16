# Minstrel Launchpad

[Minstrel Launchpad](https://minstrelplayer.org/launchpad) runs next to your media server and lets the
[Minstrel](https://minstrelplayer.org) app for iOS and Android play your UPnP/DLNA and Subsonic music
libraries away from home. Phones reach it through a forwarded port or, with no port opened, through an
outbound "satellite" relay. Each phone is paired with a QR code and gets its own key.

After installing, open the **Console** (port 7444, home network only) or the app's logs for the setup link.

Host networking is required: the launchpad finds media servers with SSDP multicast.

<!-- x-readme:warnings:start -->

**!!! WARNING !!!**

This application can be granted additional elevated permissions beyond standard containerization protections, depending on the configuration. Use at your own risk.

The following additional privileges may be enabled from installing this application:

• Host Networking

<!-- x-readme:warnings:end -->
