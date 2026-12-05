{% macro config(data_path, api_port) -%}
#!/bin/sh
set -eu
umask 077

: "${CLIPROXYAPI_CLIENT_KEY:?Set a Client API Key in the TrueNAS app settings.}"
export CLIPROXYAPI_MANAGEMENT_KEY="${CLIPROXYAPI_MANAGEMENT_KEY:-}"
if [ "$CLIPROXYAPI_CLIENT_KEY" = "$CLIPROXYAPI_MANAGEMENT_KEY" ]; then
    echo 'Use different keys for client and management access.' >&2
    exit 1
fi

config="{{ data_path }}/config.yaml"
if [ -e "$config" ]; then
    set -- "$config"
else
    set -- --null-input
fi

# Apply form-owned settings atomically and preserve provider settings.
tmp=$(mktemp "{{ data_path }}/.config.XXXXXX")
trap 'rm -f "$tmp"' EXIT
yq 'with(select(documentIndex == 0);
    .config-version = 8 |
    .server.host = "" |
    .server.port = {{ api_port }} |
    .server.tls.enable = false |
    .access.api-keys = [strenv(CLIPROXYAPI_CLIENT_KEY)] |
    .management.secret-key = strenv(CLIPROXYAPI_MANAGEMENT_KEY) |
    .management.allow-remote = (strenv(CLIPROXYAPI_MANAGEMENT_KEY) != "") |
    .management.disable-control-panel = (strenv(CLIPROXYAPI_MANAGEMENT_KEY) == "") |
    .oauth.auth-dir = "{{ data_path }}/auths" |
    .oauth.providers.aistudio.ws-auth = true |
    .plugins.dir = "{{ data_path }}/plugins"
)' "$@" > "$tmp"
mv "$tmp" "$config"
{%- endmacro %}
