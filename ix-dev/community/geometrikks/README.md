# GeoMetrikks

[GeoMetrikks](https://geometrikks.dev/) is a self-hosted app that reads reverse proxy access logs and shows a live map, searchable logs and traffic analytics.

Before you install, prepare a folder with your reverse proxy access logs and a free [MaxMind account](https://geometrikks.dev/docs/get-started/geolite2/). Traefik and Caddy JSON logs work as they are. Nginx and Nginx Proxy Manager need a log format change. See the [proxy setup guide](https://geometrikks.dev/docs/sources/proxy-setup/).
