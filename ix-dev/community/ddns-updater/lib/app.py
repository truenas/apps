from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ix_lib.base import Lib
    from ix_lib.values import Values

DATA_PATH = "/updater/data"
PERMS_CONTAINER_NAME = "permissions"
DDNS_CONTAINER_NAME = "ddns"

Fail = Callable[[str], Any]


@dataclass(frozen=True)
class Field:
    key: str  # key in ddns-updater's config
    ui_key: str  # key in the app values
    convert: Callable[[Any], Any] = str
    default: Any = None


@dataclass(frozen=True)
class Provider:
    required: Sequence[Field] = ()
    optional: Sequence[Field] = ()
    # Alternative credential sets, the first one that is fully set is used
    combos: Sequence[Sequence[Field]] = ()


PROVIDERS: dict[str, Provider] = {
    "aliyun": Provider(
        required=[Field("access_key_id", "aliyun_access_key"), Field("access_secret", "aliyun_secret_key")],
    ),
    "allinkl": Provider(
        required=[Field("username", "allinkl_username"), Field("password", "allinkl_password")],
    ),
    "changeip": Provider(
        required=[Field("username", "changeip_username"), Field("password", "changeip_password")],
    ),
    "cloudflare": Provider(
        required=[Field("zone_identifier", "cloudflare_zone_id"), Field("ttl", "cloudflare_ttl", int)],
        optional=[Field("proxied", "cloudflare_proxied", bool)],
        combos=[
            [Field("token", "cloudflare_token")],
            [Field("user_service_key", "cloudflare_user_service_key")],
            [Field("email", "cloudflare_email"), Field("key", "cloudflare_api_key")],
        ],
    ),
    "dd24": Provider(required=[Field("password", "dd24_password")]),
    "ddnss": Provider(
        required=[Field("username", "ddnss_username"), Field("password", "ddnss_password")],
        optional=[Field("dual_stack", "ddnss_dual_stack", bool, default=False)],
    ),
    "desec": Provider(required=[Field("token", "desec_token")]),
    "digitalocean": Provider(required=[Field("token", "digital_ocean_token")]),
    "dnsomatic": Provider(
        required=[Field("username", "dnsomatic_username"), Field("password", "dnsomatic_password")],
    ),
    "dnspod": Provider(required=[Field("token", "dnspod_token")]),
    "domeneshop": Provider(
        required=[Field("token", "domeneshop_token"), Field("secret", "domeneshop_secret")],
    ),
    "dondominio": Provider(
        required=[Field("username", "dondominio_username"), Field("password", "dondominio_password")],
    ),
    "dreamhost": Provider(required=[Field("key", "dreamhost_key")]),
    "duckdns": Provider(required=[Field("token", "duckdns_token")]),
    "dyn": Provider(
        required=[Field("client_key", "dyn_client_key"), Field("username", "dyn_username")],
    ),
    "dynu": Provider(
        required=[Field("username", "dynu_username"), Field("password", "dynu_password")],
        optional=[Field("group", "dynu_group")],
    ),
    "dynv6": Provider(required=[Field("token", "dynv6_token")]),
    "easydns": Provider(
        required=[Field("username", "easydns_username"), Field("token", "easydns_token")],
    ),
    "freedns": Provider(required=[Field("token", "freedns_token")]),
    "gandi": Provider(
        required=[Field("ttl", "gandi_ttl", int)],
        combos=[[Field("personal_access_token", "gandi_personal_access_token")]],
    ),
    "gcp": Provider(
        required=[
            Field("project", "gcp_project"),
            Field("zone", "gcp_zone"),
            Field("credentials", "gcp_credentials", json.loads),
        ],
    ),
    "godaddy": Provider(
        required=[Field("key", "godaddy_key"), Field("secret", "godaddy_secret")],
    ),
    "goip": Provider(
        required=[Field("username", "goip_username"), Field("password", "goip_password")],
    ),
    "he": Provider(required=[Field("password", "he_password")]),
    "hetznercloud": Provider(
        required=[Field("token", "hetznercloud_token")],
        optional=[Field("ttl", "hetznercloud_ttl", int)],
    ),
    "infomaniak": Provider(
        required=[Field("username", "infomaniak_username"), Field("password", "infomaniak_password")],
    ),
    "inwx": Provider(
        required=[Field("username", "inwx_username"), Field("password", "inwx_password")],
    ),
    "ionos": Provider(required=[Field("api_key", "ionos_api_key")]),
    "ipv64": Provider(required=[Field("key", "ipv64_key")]),
    "linode": Provider(required=[Field("token", "linode_token")]),
    "loopia": Provider(
        required=[Field("username", "loopia_username"), Field("password", "loopia_password")],
    ),
    "luadns": Provider(
        required=[Field("token", "luadns_token"), Field("email", "luadns_email")],
    ),
    "myaddr": Provider(required=[Field("key", "myaddr_key")]),
    "namecheap": Provider(required=[Field("password", "namecheap_password")]),
    "name.com": Provider(
        required=[
            Field("token", "namecom_token"),
            Field("username", "namecom_username"),
            Field("ttl", "namecom_ttl", int),
        ],
    ),
    "namesilo": Provider(
        required=[Field("key", "namesilo_key")],
        optional=[Field("ttl", "namesilo_ttl", int)],
    ),
    "netcup": Provider(
        required=[
            Field("api_key", "netcup_api_key"),
            Field("password", "netcup_password"),
            Field("customer_number", "netcup_customer_number"),
        ],
    ),
    "njalla": Provider(required=[Field("key", "njalla_key")]),
    "noip": Provider(
        required=[Field("username", "noip_username"), Field("password", "noip_password")],
    ),
    "nowdns": Provider(
        required=[Field("username", "nowdns_username"), Field("password", "nowdns_password")],
    ),
    "opendns": Provider(
        required=[Field("username", "opendns_username"), Field("password", "opendns_password")],
    ),
    "ovh": Provider(
        required=[Field("mode", "ovh_mode")],
        combos=[
            [Field("username", "ovh_username"), Field("password", "ovh_password")],
            [
                Field("api_endpoint", "ovh_api_endpoint"),
                Field("app_key", "ovh_app_key"),
                Field("app_secret", "ovh_app_secret"),
                Field("consumer_key", "ovh_consumer_key"),
            ],
        ],
    ),
    "porkbun": Provider(
        required=[Field("api_key", "porkbun_api_key"), Field("secret_api_key", "porkbun_secret_api_key")],
        optional=[Field("ttl", "porkbun_ttl", int)],
    ),
    "route53": Provider(
        required=[
            Field("access_key", "route53_access_key"),
            Field("secret_key", "route53_secret_key"),
            Field("zone_id", "route53_zone_id"),
        ],
        optional=[Field("ttl", "route53_ttl", int)],
    ),
    "scaleway": Provider(
        required=[Field("secret_key", "scaleway_secret_key")],
        optional=[Field("ttl", "scaleway_ttl", int)],
    ),
    "selfhost.de": Provider(
        required=[Field("username", "selfhostde_username"), Field("password", "selfhostde_password")],
    ),
    "servercow": Provider(
        required=[
            Field("username", "servercow_username"),
            Field("password", "servercow_password"),
            Field("ttl", "servercow_ttl", int),
        ],
    ),
    "spaceship": Provider(
        required=[Field("api_key", "spaceship_api_key"), Field("api_secret", "spaceship_api_secret")],
        optional=[Field("ttl", "spaceship_ttl", int)],
    ),
    "spdyn": Provider(
        combos=[
            [Field("token", "spdyn_token")],
            [Field("user", "spdyn_username"), Field("password", "spdyn_password")],
        ],
    ),
    "strato": Provider(required=[Field("password", "strato_password")]),
    "variomedia": Provider(
        required=[Field("password", "variomedia_password"), Field("email", "variomedia_email")],
    ),
    "vercel": Provider(
        required=[Field("token", "vercel_token")],
        optional=[Field("team_id", "vercel_team_id"), Field("ttl", "vercel_ttl", int)],
    ),
    "vultr": Provider(
        required=[Field("apikey", "vultr_api_key")],
        optional=[Field("ttl", "vultr_ttl", int)],
    ),
    "zoneedit": Provider(
        required=[Field("username", "zoneedit_username"), Field("token", "zoneedit_token")],
    ),
}

# env name: (values key, label)
PUBLIC_IP_ENVS = {
    "PUBLICIP_DNS_PROVIDERS": ("public_ip_dns_providers", "Public IP DNS Providers"),
    "PUBLICIP_HTTP_PROVIDERS": ("public_ip_http_providers", "Public IP HTTP Providers"),
    "PUBLICIPV4_HTTP_PROVIDERS": ("public_ipv4_http_providers", "Public IPv4 HTTP Providers"),
    "PUBLICIPV6_HTTP_PROVIDERS": ("public_ipv6_http_providers", "Public IPv6 HTTP Providers"),
    "PUBLICIP_FETCHERS": ("public_ip_fetchers", "Public IP Fetchers"),
}


def public_ip_providers(fail: Fail, label: str, items: Sequence[Mapping[str, Any]]) -> str:
    # Provider names are limited by the questions enum, only what it can't express is checked here
    if len(items) > 1 and any(item["provider"] == "all" for item in items):
        fail(f"Expected only 1 item in [{label}] with [provider] set to [all], got [{len(items)}]")

    result = []
    for item in items:
        if item["provider"] != "custom":
            result.append(item["provider"])
            continue
        custom = item.get("custom") or ""
        if not custom.startswith("url:"):
            fail(f"Expected [custom] to start with [url:] when [provider] is [custom] for [{label}]")
        result.append(custom)
    return ",".join(result)


def provider_config(fail: Fail, item: Mapping[str, Any]) -> dict[str, Any]:
    name = item["provider"]
    provider = PROVIDERS[name]

    def required(field: Field) -> Any:
        if not item.get(field.ui_key):
            fail(f"Expected [{field.ui_key}] to be set for [{name}]")
        return field.convert(item[field.ui_key])

    result = {
        "provider": name,
        "domain": required(Field("domain", "domain")),
        "ip_version": item.get("ip_version", ""),
        "ipv6_suffix": item.get("ipv6_suffix", ""),
    }
    result.update({field.key: required(field) for field in provider.required})
    for field in provider.optional:
        if field.ui_key in item:
            result[field.key] = field.convert(item[field.ui_key])
        elif field.default is not None:
            result[field.key] = field.default

    if provider.combos:
        combo = next((c for c in provider.combos if all(item.get(f.ui_key, "") != "" for f in c)), None)
        if combo is None:
            options = ", ".join(f"[{', '.join(f.key for f in c)}]" for c in provider.combos)
            fail(f"Expected provider [{name}] to have at least one of the following combinations: {options}")
        else:
            result.update({field.key: required(field) for field in combo})

    return result


def render(lib: "Lib", values: "Values") -> dict[str, Any]:
    tpl = lib.Render(values)
    fail = tpl.funcs["fail"]
    ddns = values["ddns"]
    run_as = values["run_as"]
    web_port = values["network"]["web_port"]

    providers_config = {"settings": [provider_config(fail, item) for item in ddns["config"]]}

    c1 = tpl.add_container(DDNS_CONTAINER_NAME, "image")
    perm_container = tpl.deps.perms(PERMS_CONTAINER_NAME)
    perms_config = {"uid": run_as["user"], "gid": run_as["group"], "mode": "check"}

    c1.set_user(run_as["user"], run_as["group"])
    if values.get("ci"):
        c1.healthcheck.disable()
    else:
        c1.healthcheck.set_custom_test(["CMD", "/updater/ddns-updater", "healthcheck"])
        c1.healthcheck.set_interval(60)

    c1.environment.add_env("LISTENING_ADDRESS", f":{web_port['port_number']}")
    c1.environment.add_env("DATADIR", DATA_PATH)
    c1.environment.add_env("BACKUP_DIRECTORY", DATA_PATH)
    c1.environment.add_env("PERIOD", ddns["period"])
    c1.environment.add_env("BACKUP_PERIOD", ddns["backup_period"])
    c1.environment.add_env("HTTP_TIMEOUT", ddns["http_timeout"])
    c1.environment.add_env("UPDATE_COOLDOWN_PERIOD", ddns["update_cooldown_period"])
    c1.environment.add_env("SHOUTRRR_ADDRESSES", ",".join(ddns["shoutrrr_addresses"]))
    c1.environment.add_env("PUBLICIP_DNS_TIMEOUT", ddns["public_dns_timeout"])
    for env, (key, label) in PUBLIC_IP_ENVS.items():
        c1.environment.add_env(env, public_ip_providers(fail, label, ddns[key]))
    c1.environment.add_env("CONFIG", json.dumps(providers_config, sort_keys=True))
    c1.environment.add_user_envs(ddns["additional_envs"])

    c1.add_port(web_port)

    c1.add_storage(DATA_PATH, values["storage"]["data"])
    perm_container.add_or_skip_action("data", values["storage"]["data"], perms_config)

    for store in values["storage"]["additional_storage"]:
        c1.add_storage(store["mount_path"], store)
        perm_container.add_or_skip_action(store["mount_path"], store, perms_config)

    if perm_container.has_actions():
        perm_container.activate()
        c1.depends.add_dependency(PERMS_CONTAINER_NAME, "service_completed_successfully")

    tpl.portals.add(web_port)

    tpl.notes.declare_risk("host_network")

    return tpl.render()
