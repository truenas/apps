# Dell Multi-Fan Controller

[Dell Multi-Fan Controller](https://github.com/BlueBlock/dell-multi-fan-controller) is a lightweight single-container Rust and ipmitool fan controller for managing custom temperature-to-fan curves across Dell PowerEdge iDRAC fleets, with an embedded Web UI, interactive First-Time Setup Wizard (write-only secrets and auto-created least-privilege iDRAC accounts), Prometheus metrics, and Home Assistant MQTT Auto-Discovery.

<!-- x-readme:warnings:start -->

**!!! WARNING !!!**

This application can be granted additional elevated permissions beyond standard containerization protections, depending on the configuration. Use at your own risk.

The following additional privileges may be enabled from installing this application:

• Host Networking

<!-- x-readme:warnings:end -->
