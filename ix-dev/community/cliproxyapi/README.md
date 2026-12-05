# CLIProxyAPI

CLIProxyAPI connects OpenAI, Anthropic, and Gemini clients to configured model providers through one API endpoint.

Set a Client API Key during installation. For OpenAI-compatible clients, append **/v1** to the app's address and send the Client API Key as a bearer token. Use the published app port on a trusted network or behind an HTTPS reverse proxy.

Set a separate Management Key to enable the optional Management UI at **/management.html**. Configure a provider there or edit **config.yaml** in the app's data storage. For remote Codex OAuth, paste the full browser redirect URL into the Management UI after signing in. [Provider setup documentation](https://help.router-for.me/)

The data storage holds the configuration, provider credentials, and application state. Keep this dataset and its backups private. For a Host Path, use a dedicated dataset and grant the configured user and group write access. If you change those IDs later, transfer ownership of existing files to the new IDs. The app applies the listener and authentication settings from the TrueNAS form on deployment. Use the form to change either key.
