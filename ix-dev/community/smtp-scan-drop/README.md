# SMTP Scan Drop

[SMTP Scan Drop](https://github.com/MikeDuhm/smtp-scan-drop) is a minimalist LAN SMTP server that receives email attachments from older network scanners (e.g., Canon, Brother, HP, or Kyocera without SMBv2/SMBv3) and saves them directly to a configured folder.

## Scanner Configuration

- **SMTP Server:** IP address of the TrueNAS server
- **SMTP Port:** Configured host port (default: `30738`)
- **TLS/SSL and SMTP Auth:** Disabled
- **Sender and Recipient:** Any syntactically valid dummy address such as `scanner@local.lan`
