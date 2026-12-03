# WatchZit

[WatchZit](https://github.com/Max-Zit/watchzit) is a self-hosted network and infrastructure monitoring server. It
watches routers, switches, firewalls, servers, printers, UPSs and services over ping, SNMP, HTTP and a small agent,
draws them on live network maps, keeps their measurements and alerts by email, chat or webhook. It also receives
syslog messages, SNMP traps and traffic flows (NetFlow, IPFIX, sFlow).

After the first start, open the web UI and create the first administrator with the setup token from the app logs
(or the file setup-token.txt in the data storage). The syslog, trap and flow ports are off by default: publishing
one here turns that receiver on, on the same port; the WatchZit console then shows the receivers as set by the app.
See [watchzit.com](https://watchzit.com/) and the guide built into the console.
