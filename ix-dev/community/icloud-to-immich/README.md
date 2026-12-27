# iCloud to Immich

[iCloud to Immich](https://github.com/xkenricx/icloud-to-immich) moves your iCloud Photos, or a
Google Photos export (Google Takeout), into your own [Immich](https://immich.app). Each photo and
video is uploaded and then checked in Immich, so you can see exactly what arrived. Live Photos keep
their motion, edited photos keep their original, and albums are recreated. Afterwards, only if you
want, it frees up the space in iCloud for photos that are confirmed in Immich.

Open it with the **Web UI** button: the link includes your access key. Everyone in the household
signs in to their own Immich (and iCloud) privately.

For a Google Takeout export, the page can read the zip files straight from your own computer.
To use an export kept on this server instead, add it under **Additional Storage** with mount path
**/takeout** and **Read Only**.
