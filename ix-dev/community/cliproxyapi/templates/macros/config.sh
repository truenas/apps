{% macro config(values) -%}
#!/bin/sh
set -eu
umask 077

data_dir="{{ values.consts.data_path }}"
config="$data_dir/config.yaml"
if [ -e "$config" ] || [ -L "$config" ]; then
    exit 0
fi

# Only publish a complete first-install config containing its generated credentials.
tmp=$(mktemp "$data_dir/.config.XXXXXX")
key_tmp=""
trap 'rm -f "$tmp"; if [ -n "$key_tmp" ]; then rm -f "$key_tmp"; fi' EXIT
client_key=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
{% if values.cliproxyapi.enable_initial_management %}
management_key=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
{% endif %}

cat > "$tmp" <<EOF
config-version: 8
server:
  port: {{ values.consts.internal_web_port }}
access:
  api-keys:
    - "$client_key"
{% if values.cliproxyapi.enable_initial_management %}
management:
  secret-key: "$management_key"
  allow-remote: true
{% endif %}
oauth:
  auth-dir: "$data_dir/auths"
plugins:
  dir: "$data_dir/plugins"
EOF

{% if values.cliproxyapi.enable_initial_management %}
# Make the first-login key retrievable before activating the config that requires it.
key_tmp=$(mktemp "$data_dir/.management-key.XXXXXX")
printf '%s\n' "$management_key" > "$key_tmp"
mv -T "$key_tmp" "$data_dir/initial-management-key.txt"
{% endif %}
mv -T "$tmp" "$config"
{%- endmacro %}
