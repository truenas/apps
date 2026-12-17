{% macro runner_script() -%}
#!/bin/bash
# Runs the Omnigent host and starts it again when it stops.
child=""
trap '[ -n "$child" ] && kill -TERM "$child" 2>/dev/null && wait "$child"; exit 0' TERM INT
mkdir -p "$HOME/.omnigent"
tokens="$HOME/.omnigent/auth_tokens.json"

until [ -s "$tokens" ]; do
  echo "This runner is not signed in. Open a shell in this container and run: omnigent login $OMNIGENT_URL"
  sleep 30 &
  wait $!
done

delay=5
while true; do
  start=$SECONDS
  omnigent host --server "$OMNIGENT_URL" --non-interactive &
  child=$!
  wait "$child"
  child=""
  if [ $((SECONDS - start)) -ge 60 ]; then
    delay=5
    continue
  fi
  echo "The Omnigent host stopped early. If this repeats, sign in again: omnigent login $OMNIGENT_URL"
  sleep "$delay" &
  wait $!
  delay=$((delay * 2))
  [ "$delay" -gt 300 ] && delay=300
done
{%- endmacro %}

{% macro healthcheck_script() -%}
#!/bin/bash
# Healthy while the runner waits for a manual sign in, then when it is connected.
[ -s "$HOME/.omnigent/auth_tokens.json" ] || exit 0
omnigent host status --json 2>/dev/null | grep -Eq '"host_status": *"online"'
{%- endmacro %}
