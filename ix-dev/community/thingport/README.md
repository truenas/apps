# Thingport

[Thingport](https://thingport.net/) is a self-hosted library that imports, organises, designs, and never loses your favourite 3D print models.

Documentation and source: https://github.com/Thingport/Thingport

## FlareSolverr

FlareSolverr is not bundled. To import from sites that sit behind a Cloudflare challenge, install the FlareSolverr app from the TrueNAS catalog, then set its URL in Thingport under Administration, Connections, FlareSolverr.

## First start

Thingport creates its own authentication secret on first start and keeps it in its data storage (`/app/data`). Keep that storage when you back up or move the app.
