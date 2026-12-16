# tspages

[tspages](https://github.com/Radiergummi/tspages) is a lightweight static site hosting platform
for your Tailscale network. Each site gets its own HTTPS tailnet hostname with automatic TLS,
and access is controlled through Tailscale application grants — no shared secrets,
no separate auth layer.

<!-- x-readme:warnings:start -->

**!!! WARNING !!!**

This application can be granted additional elevated permissions beyond standard containerization protections, depending on the configuration. Use at your own risk.

The following additional privileges may be enabled from installing this application:

• Host Networking

<!-- x-readme:warnings:end -->
