{% macro login_script() -%}
#!/bin/bash
# Signs the runner in to the Omnigent server before the runner starts.
# Always exits 0: a failed sign in must not stop the rest of the app.
tokens="$HOME/.omnigent/auth_tokens.json"
if ! mkdir -p "$HOME/.omnigent" || ! touch "$HOME/.omnigent/.write-test"; then
  echo "Cannot write to [$HOME]. Check the permissions of the data storage of this runner."
  exit 0
fi
rm -f "$HOME/.omnigent/.write-test"

echo "Signing in to [$OMNIGENT_URL] as [$OMNIGENT_LOGIN_USERNAME]..."
out=$(printf '%s\n%s\n' "$OMNIGENT_LOGIN_USERNAME" "$OMNIGENT_LOGIN_PASSWORD" | omnigent login "$OMNIGENT_URL" 2>&1)
if [ $? -eq 0 ] && [ -s "$tokens" ]; then
  echo "Signed in."
  exit 0
fi

echo "Sign in failed:"
echo "$out" | grep -v -F -- "$OMNIGENT_LOGIN_PASSWORD" | grep -i "error" | tail -n 3
if [ -s "$tokens" ]; then
  echo "Keeping the sign in that is already stored."
else
  echo "Check the admin username and password in the app configuration,"
  echo "or sign in from the shell of the runner: omnigent login $OMNIGENT_URL"
fi
exit 0
{%- endmacro %}
