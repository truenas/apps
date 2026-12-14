# VaultBridge

[VaultBridge](https://github.com/mrtrollex/VaultBridge) is a self-hosted knowledge search for Markdown vaults with
local semantic indexing, REST/MCP access, and a web library.

**TrueNAS setup and upgrade from 1.6**

Read the [VaultBridge 2.0 upgrade and recovery guide](https://github.com/mrtrollex/VaultBridge/blob/v2.0.0/docs/V200_RELEASE_NOTES.md#upgrade-and-recovery)
before upgrading. Stop VaultBridge and other writers before backing up the vault and index. Keep the prior app settings
and image available for rollback. Existing installations must keep their vault and data mounts, service user and group,
port, API keys, and any Additional Environment Variables needed by their clients.

**Service and storage.** Configure a dedicated HTTPS reverse proxy and set its hostname and direct peer address in
the app settings. Select durable storage for application state. Set **Account continuity guard** to a private,
precreated Host Path outside the app-managed datasets and state rollback snapshots. The selected app user must be able
to write to both locations.

**Storage verification.** Independently verify the vault and index datasets before generating a
[storage identity receipt](https://github.com/mrtrollex/VaultBridge/blob/v2.0.0/docs/VB161B_STORAGE.md#record-confirmed-directories).
Mount the receipt directory at **/operator** as read-only under **Additional Storage**. The app expects
**/operator/storage.json** unless **STORAGE_IDENTITY_FILE** specifies a different path in Additional Environment
Variables. Check that the full receipts still match after recreation before activating a workspace.

**Activation.** Follow the [administrator claim, import, and activation guide](https://github.com/mrtrollex/VaultBridge/blob/v2.0.0/docs/VB161F_DEPLOYMENT.md#claim-import-and-activate).
For an existing 1.6.0 vault without an administrator store, choose the 1.6.0 upgrade baseline. The container liveness
check can succeed while the workspace is still unavailable. Verify workspace readiness, a protected read of known
Markdown, and the expected MCP permissions before resuming writes.

**Rollback.** Stop writers and preserve the current Markdown. Rolling back a vault ixVolume dataset can remove
post-upgrade notes. Restore or reconcile those notes before resuming writes. Restore the prior configuration and
verified compatible index separately from the account state and continuity record.

<!-- x-readme:warnings:start -->

**!!! WARNING !!!**

This application can be granted additional elevated permissions beyond standard containerization protections, depending on the configuration. Use at your own risk.

The following additional privileges may be enabled from installing this application:

• Host Networking

<!-- x-readme:warnings:end -->
