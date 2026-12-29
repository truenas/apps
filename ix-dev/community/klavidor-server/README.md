# Klavidor Server

[Klavidor Server](https://github.com/Arsslensoft/Klavidor-Server) is a self-hosted, end-to-end encrypted server for the **Klavidor** password manager and authenticator. It syncs logins, one-time codes, passkeys and files between the mobile app, the browser extension and its built-in web vault.

The first start writes a one-time setup code to the app's log. The setup page asks for it to create the first admin. The page works over HTTPS only, so put a reverse proxy with a valid certificate in front.
