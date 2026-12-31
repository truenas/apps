# SMTP Scan Drop

Minimalistischer LAN-SMTP-Server, der E-Mail-Anhaenge von aelteren Netzwerkscannern (z. B. Canon, Brother, HP oder Kyocera ohne SMBv2/SMBv3) entgegennimmt und direkt in einem konfigurierten Ordner ablegt.

## Scanner-Konfiguration

- **SMTP-Server:** IP-Adresse des TrueNAS-Servers
- **SMTP-Port:** Konfigurierter Host-Port (Standard: `2525`)
- **TLS/SSL und SMTP-Auth:** Deaktiviert
- **Absender und Empfaenger:** Beliebige syntaktisch gueltige Dummy-Adresse wie `scanner@local.lan`
