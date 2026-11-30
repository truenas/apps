# Gibson's Broadband Monitor

Gibson's Broadband Monitor runs scheduled broadband speed and latency tests,
checks availability, and records outages. It provides historical charts, CSV
exports, optional ntfy alerts, and a dashboard in 16 languages. Measurements and
settings stay in a local SQLite database.

Set a dashboard password and a long, stable session secret during installation.
Full speed tests run hourly by default and consume internet data.

Optional Server Network Usage mounts the host's `/proc/1/net/dev` file read-only.
It measures traffic on the selected host interface, including LAN transfers.
Usage totals are available after two samples about a minute apart.

The container starts as root to prepare its data directory, then runs the
application as UID and GID 10001.
