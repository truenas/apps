# BrowserBox

[BrowserBox](https://browserbox.io/go/cat-truenas?to=evaluate) is remote browser isolation you host yourself.
Web pages run in a Chrome on your TrueNAS and only a stream of the page reaches the user's device.

**Bring your own license.** BrowserBox is commercial software. This app runs the official image and does not
start without your own license key. Get a license or a 7-day evaluation at
[browserbox.io/go/cat-truenas?to=evaluate](https://browserbox.io/go/cat-truenas?to=evaluate).
Installing also needs you to accept the [BrowserBox license terms](https://github.com/BrowserBox/BrowserBox/blob/main/LICENSE.md).

BrowserBox uses four consecutive ports: the WebUI port, the two below it (audio, documents) and the one above it (DevTools).
Sign-in needs HTTPS: pick a TrueNAS certificate for the hostname you set, or put a reverse proxy that terminates HTTPS in
front of all four ports. Needs at least 4 GB of RAM.

<!-- x-readme:warnings:start -->

**!!! WARNING !!!**

This application can be granted additional elevated permissions beyond standard containerization protections, depending on the configuration. Use at your own risk.

The following additional privileges may be enabled from installing this application:

• Host Networking

<!-- x-readme:warnings:end -->
