# Mailwoman

[Mailwoman](https://mailwoman.post) is a self-hosted postal-address parser and geocoder HTTP API.

By default, Mailwoman boots in parse-only mode using the neural model weights baked into the image, so address parsing works out of the box without a gazetteer.

To enable geocoding, batch, and reverse endpoints, mount a host directory at /data and pull the worldwide places gazetteer (~5.1 GB) into it using the same image: docker run --rm --user 568:568 -v /path/to/mailwoman-data:/data ghcr.io/sister-software/mailwoman:13.1.0-distroless node_modules/mailwoman/out/cli/main.js data pull places

Ensure the host directory is writable by UID/GID 568 (or the configured Run As user and group) when running data pull.
