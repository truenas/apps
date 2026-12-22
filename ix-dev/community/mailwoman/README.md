# Mailwoman

[Mailwoman](https://mailwoman.post) is a self-hosted postal-address parser, geocoder, and drop-in Nominatim, Photon, and libpostal API.

By default, Mailwoman boots in parse-only mode using the neural model weights baked into the image. To enable geocoding, batch, and reverse endpoints, mount a directory containing SQLite gazetteer databases at /data.

<!-- x-readme:warnings:start -->

**!!! WARNING !!!**

This application can be granted additional elevated permissions beyond standard containerization protections, depending on the configuration. Use at your own risk.

The following additional privileges may be enabled from installing this application:

• Host Networking

<!-- x-readme:warnings:end -->
