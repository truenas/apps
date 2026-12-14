# Mealie

[Mealie](https://mealie.io) is a self-hosted recipe manager and meal planner

**Database engine:** Mealie can use Postgres (the default) or SQLite. The engine is chosen at install and cannot be changed later.
To switch, install a new Mealie app and move your data with Mealie's backup and restore.

With SQLite, the database is stored in the Mealie Data Storage. The Mealie Postgres Data Storage is still
created but never used: leave it on the default ixVolume.
