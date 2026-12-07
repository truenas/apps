{% macro config(values) -%}
#!/bin/sh
set -eu
umask 077

config="{{ values.consts.data_path }}/config.yaml"
port={{ values.network.web_port.port_number }}

if [ -s "$config" ] && [ "$(yq 'select(documentIndex == 0) | .server.port // .port' "$config")" = "$port" ]; then
    exit 0
fi

# Publish only a complete config. Keeping the temporary file on the dataset makes the rename atomic.
tmp=$(mktemp "{{ values.consts.data_path }}/.config.XXXXXX")
key_tmp=""
trap 'rm -f "$tmp"; if [ -n "$key_tmp" ]; then rm -f "$key_tmp"; fi' EXIT

if [ -s "$config" ]; then
    # The server listener must match the port used by Compose and the health check.
    yq 'with(select(documentIndex == 0); .server.port = {{ values.network.web_port.port_number }})' "$config" > "$tmp"
else
    CLIPROXYAPI_CLIENT_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
    {% if values.cliproxyapi.enable_initial_management %}
    CLIPROXYAPI_MANAGEMENT_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
    {% else %}
    CLIPROXYAPI_MANAGEMENT_KEY=""
    {% endif %}
    export CLIPROXYAPI_CLIENT_KEY CLIPROXYAPI_MANAGEMENT_KEY

    yq --null-input '
        .config-version = 8 |
        .server.port = {{ values.network.web_port.port_number }} |
        .access.api-keys = [strenv(CLIPROXYAPI_CLIENT_KEY)] |
        .management.secret-key = strenv(CLIPROXYAPI_MANAGEMENT_KEY) |
        .management.allow-remote = (strenv(CLIPROXYAPI_MANAGEMENT_KEY) != "") |
        .oauth.auth-dir = "{{ values.consts.data_path }}/auths" |
        .plugins.dir = "{{ values.consts.data_path }}/plugins"
    ' > "$tmp"

    {% if values.cliproxyapi.enable_initial_management %}
    # Make the first-login key retrievable before activating the config that requires it.
    key_tmp=$(mktemp "{{ values.consts.data_path }}/.management-key.XXXXXX")
    printf '%s\n' "$CLIPROXYAPI_MANAGEMENT_KEY" > "$key_tmp"
    mv -T "$key_tmp" "{{ values.consts.data_path }}/initial-management-key.txt"
    {% endif %}
fi

mv "$tmp" "$config"
{%- endmacro %}
