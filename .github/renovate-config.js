// Indentation of repository/tag under images.<name> in ix_values.yaml
const INDENT = " ".repeat(4);

// Builds the repository/tag lines of an image in ix_values.yaml.
// Used for both the match regex and the replace template, so they always have the same shape.
function imageLines(repository, tag) {
  return `${INDENT}repository: ${repository}\n${INDENT}tag: ${tag}`;
}

module.exports = {
  extends: [],
  // https://docs.renovatebot.com/self-hosted-configuration/#dryrun
  dryRun: null,
  // https://docs.renovatebot.com/configuration-options/#gitauthor
  gitAuthor: "bugclerk <bugclerk@ixsystems.com>",
  // https://docs.renovatebot.com/self-hosted-configuration/#onboarding
  onboarding: false,
  // https://docs.renovatebot.com/configuration-options/#dependencydashboard
  dependencyDashboard: true,
  // https://docs.renovatebot.com/self-hosted-configuration/#platform
  platform: "github",
  // https://docs.renovatebot.com/self-hosted-configuration/#repositories
  repositories: ["truenas/apps"],
  // https://docs.renovatebot.com/self-hosted-configuration/#allowedcommands
  // TODO: Restrict this.
  allowedCommands: ["^.*"],
  // https://docs.renovatebot.com/configuration-options/#hostrules
  hostRules: [
    {
      // Renovate has no default rate limit for ghcr.io, and a single 429 can abort the whole run.
      // Default is the catch-all for any host of 16.
      matchHost: "ghcr.io",
      maxRequestsPerSecond: 10,
    },
  ],
  enabledManagers: ["custom.regex", "github-actions"],
  customManagers: [
    {
      customType: "regex",
      // Match only ix_values.yaml files in the ix-dev directory
      managerFilePatterns: ["/^ix-dev/.*/ix_values\\.yaml$/"],
      // Matches the repository name, the tag and the optional digest (tag@sha256:...) of each image
      matchStrings: [
        imageLines(
          /(?<depName>[^\s]+)/.source,
          /["']?(?<currentValue>[^\s"'@]+)(?:@(?<currentDigest>sha256:[a-f0-9]+))?["']?/
            .source,
        ),
      ],
      // Needed to add a digest to a tag that has none (pinDigest).
      // Always quote the tag, some tags (eg 4.47, 20260916_075031) are only strings because they are quoted.
      // https://docs.renovatebot.com/configuration-options/#custommanagersautoreplacestringtemplate
      autoReplaceStringTemplate: imageLines(
        "{{{depName}}}",
        '"{{{newValue}}}{{#if newDigest}}@{{{newDigest}}}{{/if}}"',
      ),
      // Use the docker datasource on matched images
      datasourceTemplate: "docker",
    },
  ],
  packageRules: [
    {
      matchManagers: ["custom.regex"],
      matchDatasources: ["docker"],
      // Pin every image to its digest (tag@sha256:...). Scoped here so gh-actions are not pinned.
      // https://docs.renovatebot.com/configuration-options/#pindigests
      pinDigests: true,
      postUpgradeTasks: {
        // What to "git add" after the commands are run
        fileFilters: [
          "ix-dev/**/app.yaml", // For the version update
          "ix-dev/**/templates/**", // For the app lib versioned dir
        ],
        // Execute the following commands for every dep.
        executionMode: "update",
        commands: [
          // https://docs.renovatebot.com/templates/#other-available-fields
          "./.github/scripts/renovate_bump.sh {{{packageFileDir}}} patch {{{depName}}} {{{newValue}}} {{{branchName}}}",
        ],
      },
    },
    {
      // Never pin quay.io images. Quay garbage-collects manifests that are no longer
      // referenced by a tag, so a pinned digest disappears once its tag moves.
      matchDatasources: ["docker"],
      matchPackageNames: ["quay.io/**"],
      pinDigests: false,
    },
    {
      // Never pin HexOS. It updates itself after the claim, so the catalog stays on a bare latest.
      matchDatasources: ["docker"],
      matchPackageNames: ["eshtek/hexos"],
      pinDigests: false,
    },
    {
      matchManagers: ["github-actions"],
      addLabels: ["actions"],
      groupName: "gh-actions",
      additionalBranchPrefix: "gh-actions",
    },
    {
      matchDatasources: ["docker"],
      matchUpdateTypes: ["major"],
      labels: ["major"],
    },
    {
      matchDatasources: ["docker"],
      matchUpdateTypes: ["minor"],
      groupName: "updates-patch-minor",
      labels: ["minor"],
      // Assembling the changelogs for this group stalls renovate for ~60s,
      // long enough for the pooled connection to api.github.com to go stale,
      // which makes the POST /pulls that follows fail with EPIPE/ECONNRESET.
      // https://docs.renovatebot.com/configuration-options/#fetchchangelogs
      fetchChangeLogs: "off",
    },
    {
      matchDatasources: ["docker"],
      matchUpdateTypes: ["patch"],
      groupName: "updates-patch-minor",
      labels: ["patch"],
      fetchChangeLogs: "off",
    },
    {
      matchDatasources: ["docker"],
      labels: ["enterprise"],
      groupName: "enterprise",
      matchFileNames: ["ix-dev/enterprise/**"],
    },
    // Keep digest changes out of the version update PRs.
    // These come after the enterprise rule, so enterprise digests land here as well.
    {
      // Adding a digest to a tag that has none
      matchDatasources: ["docker"],
      matchUpdateTypes: ["pinDigest"],
      groupName: "pin-digests",
      labels: ["pin-digest"],
      fetchChangeLogs: "off",
    },
    {
      // Same tag, new digest (upstream rebuilt the tag)
      matchDatasources: ["docker"],
      matchUpdateTypes: ["digest"],
      groupName: "digest-updates",
      labels: ["digest"],
      fetchChangeLogs: "off",
      // Only create/update the PR on mondays, it is merged weekly.
      // updateNotScheduled: false, so the open PR is not updated on the other days either.
      // https://docs.renovatebot.com/configuration-options/#schedule
      schedule: ["* * * * 1"],
      updateNotScheduled: false,
    },
    // Custom versioning matching
    // https://docs.renovatebot.com/modules/versioning/regex/#rangesconstraints
    customVersioning(
      // There are tags with date format (24.08.0), but newer versions are semver
      // We still limit major to 1 digit, as we don't want to match "24.08.0" as a major version
      // This is something that we need to investigate if one of the images start having 2 digit major versions
      "^(?<major>\\d{1})\\.(?<minor>\\d+)\\.(?<patch>\\d+)$",
      [
        "ghcr.io/linuxserver/deluge",
        "ghcr.io/linuxserver/heimdall",
        "ghcr.io/linuxserver/transmission",
      ],
    ),
    customVersioning(
      // vYYYY.MM.DD
      "^v(?<major>\\d{4})\\.(?<minor>\\d{2})\\.(?<patch>\\d{2})$",
      ["ghcr.io/fancydirty/mediary-scout"],
    ),
    customVersioning(
      // YYYY-MM-DD-rN
      "^(?<major>\\d{4})-(?<minor>\\d{2})-(?<patch>\\d{2})-r(?<build>\\d+)$",
      ["ghcr.io/zoeyvid/npmplus"],
    ),
    customVersioning(
      // 1.16.1 - There are some tags like 1.120.20221218 that are not semver and are too old
      "^(?<major>\\d{1})\\.(?<minor>\\d{2})\\.(?<patch>\\d+)$",
      ["ghcr.io/linuxserver/kasm"],
    ),
    customVersioning(
      // The current major version is 2.x.x, but there is a random 5.x.x tag.
      // So we limit it to 0-4 for major. Date issue mentioned above still stands
      "^(?<major>[0-4]{1})\\.(?<minor>\\d+)\\.(?<patch>\\d+)$",
      ["ghcr.io/linuxserver/diskover", "ghcr.io/linuxserver/calibre-web"],
    ),
    customVersioning(
      // abc123-ls241
      "^(?<build>[a-z0-9]+)-ls(?<major>\\d{1})(?<minor>\\d{1})(?<patch>\\d{1})$",
      ["ghcr.io/linuxserver/tvheadend", "ghcr.io/linuxserver/lazylibrarian"],
    ),
    customVersioning(
      // v0.8.1-omnibus
      "^v(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-omnibus$",
      ["ghcr.io/analogj/scrutiny"],
    ),
    customVersioning(
      // 1.40.2.8395-c67dce28e
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)\\.(?<build>[0-9]{3,5}-[a-f0-9]{7,9})$",
      ["plexinc/pms-docker"],
    ),
    customVersioning(
      // Older versions was 20220101 and newer versions are 240101
      "^(?<major>\\d{2})(?<minor>\\d{2})(?<patch>\\d{2})$",
      ["photoprism/photoprism"],
    ),
    customVersioning(
      // RELEASE.2024-08-26T15-33-07Z (stable), RELEASE.2024-08-26T15-33-07Z.oem (enterprise)
      // compatibility keeps each app on its own tag flavor
      "^RELEASE\\.(?<major>\\d+)-(?<minor>\\d+)-(?<patch>\\d+)T\\d+-\\d+-\\d+Z(?<compatibility>\\.oem)?$",
      ["quay.io/minio/aistor/minio", "pgsty/silo"],
    ),
    customVersioning(
      // version-6.0.0
      "^version-(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)$",
      ["fireflyiii/core", "fireflyiii/data-importer"],
    ),
    customVersioning(
      // 2.462.1-jdk21
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-jdk21$",
      ["jenkins/jenkins"],
    ),
    customVersioning(
      // 1.2.3.0, but not 1.2.3.4 (4th digit != 0 equals beta)
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)\\.0$",
      ["emby/embyserver"],
    ),
    customVersioning(
      // 2023.12.31-3535377c9
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-.+$",
      ["ghcr.io/searxng/searxng"],
    ),
    customVersioning(
      // tailscale considers beta releases when minor part ends with an odd number
      "^v(?<major>\\d+)\\.(?<minor>\\d+[02468]+)\\.(?<patch>\\d+)$",
      ["ghcr.io/tailscale/tailscale"],
    ),
    customVersioning(
      // 3.0.0.0-full
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)\\.(?<build>\\d+)-full$",
      ["apache/tika"],
    ),
    customVersioning(
      // 20250122_091948 {year}{month}{day}_{build}
      "^(?<major>\\d{4})(?<minor>\\d{2})(?<patch>\\d{2})_(?<build>\\d+)$",
      [
        "ghcr.io/nextcloud-releases/aio-imaginary",
        "ghcr.io/nextcloud-releases/aio-talk",
        "ghcr.io/nextcloud-releases/aio-talk-recording",
      ],
    ),
    customVersioning(
      // 2024.10.22-7ca5933
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-(?<build>.+)$",
      ["ghcr.io/corentinth/it-tools"],
    ),
    customVersioning(
      // 2026.10.11-g1b6b5d0 `-g` plus hash
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-g[0-9a-f]+$",
      ["ghcr.io/coffey-labs/ihasmail"],
    ),
    customVersioning(
      // 2.5.x -- Yes x is exact value and not a placeholder
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.x$",
      ["uroni/urbackup-server"],
    ),
    customVersioning(
      // 1.1.11-1 or 1.1.11
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)(-(?<build>\\d+))?$",
      ["ghcr.io/rustdesk/rustdesk-server", "ghcr.io/openclaw/openclaw"],
    ),
    customVersioning(
      // 9.1.2-stable
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-stable$",
      ["ghcr.io/lms-community/lyrionmusicserver"],
    ),
    customVersioning(
      // 2.1.0.3-stable
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)\\.(?<build>\\d+)-stable$",
      ["duplicati/duplicati"],
    ),
    customVersioning(
      // 18.0-20250218
      "^(?<major>\\d+)\\.(?<minor>\\d+)-(?<patch>\\d+)$",
      ["odoo"],
    ),
    customVersioning(
      // 1.0.0-hash
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-(?<build>.+)$",
      ["ghcr.io/truenas/containers/nextcloud-notify-push"],
    ),
    customVersioning(
      // 1.0.0-fpm-hash
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-fpm-(?<build>.+)$",
      ["ghcr.io/truenas/containers/nextcloud-fpm"],
    ),
    customVersioning(
      // v0.137.0-noble-lite
      "^v(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-noble-(?<compatibility>full|nvidia|lite)$",
      ["ghcr.io/koush/scrypted"],
    ),
    customVersioning(
      // v24.7
      "^v(?<major>\\d+)\\.(?<minor>\\d+)$",
      ["ghcr.io/nzbgetcom/nzbget"],
    ),
    customVersioning(
      // 0.96
      "^(?<major>\\d+)\\.(?<minor>\\d+)$",
      ["bbernhard/signal-cli-rest-api"],
    ),
    customVersioning(
      // vanilla-1.4.4.9
      "^vanilla-(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)\\.(?<build>\\d+)(-\\d+)?$",
      ["ryshe/terraria"],
    ),
    customVersioning(
      // 335
      "^(?<patch>\\d+)$",
      ["quay.io/cockpit/ws"],
    ),
    customVersioning(
      // 6.1.4.2
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)\\.(?<build>\\d+)$",
      ["ghcr.io/justarchinet/archisteamfarm", "ghcr.io/karamble/dcrpulse-tor"],
    ),
    customVersioning(
      // 0.1.4.2
      "^0\\.(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)$",
      ["ghcr.io/sassanix/warracker/main"],
    ),
    customVersioning(
      // amd64-3.3.13
      "^amd64-(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)$",
      ["joplin/server"],
    ),
    customVersioning(
      // v1.52.0-jammy
      // The distro is captured as "compatibility", so a jammy pin never updates to a noble tag
      "^v(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)(-(?<compatibility>resolute|noble|jammy))?$",
      ["mcr.microsoft.com/playwright"],
    ),
    customVersioning(
      // i2p-2.8.1
      "^i2p-(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)(-(?<build>\\d+))?$",
      ["geti2p/i2p"],
    ),
    customVersioning(
      // 0.18.0-rootless
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-rootless$",
      ["ghcr.io/sysadminsmedia/homebox"],
    ),
    customVersioning(
      // 18-3.6
      // The pg major is captured as "compatibility", so a pg18 pin only ever updates to another pg18 tag
      "^(?<compatibility>18|19)-(?<major>\\d+)\\.(?<minor>\\d+)$",
      ["postgis/postgis"],
    ),
    customVersioning(
      // 0.8.1-pg18-trixie
      // The pg major (and the distro suffix) is captured as "compatibility",
      // so a pg17 pin only ever updates to another pg17 tag of the same variant
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-(?<compatibility>pg(?:16|17|18|19)(?:-\\w+)?)$",
      ["pgvector/pgvector"],
    ),
    customVersioning(
      // 18-vectorchord0.3.0
      // The pg major is captured as "compatibility", so a pg18 pin only ever updates to another pg18 tag
      "^(?<compatibility>18|19)-vectorchord(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)$",
      ["ghcr.io/immich-app/postgres"],
    ),
    customVersioning(
      // v1.134.0(-cuda|rocm|openvino)?
      "^v(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)(?:-(?<compatibility>cuda|rocm|openvino))?$",
      ["ghcr.io/immich-app/immich-machine-learning", "ghcr.io/open-noodle/gallery-ml"],
    ),
    customVersioning(
      // 1.0.8-aio
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-(?<compatibility>heavy-aio|aio)$",
      ["ghcr.io/calagopus/panel"],
    ),
    customVersioning(
      // stable-2.0.55
      "^stable-(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)$",
      ["factoriotools/factorio"],
    ),
    customVersioning(
      // 5.15.24.18
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)\\.(?<build>\\d+)$",
      ["mbentley/omada-controller"],
    ),
    customVersioning(
      // 0.7.6-nbxyz4
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-nbxyz(?<build>\\d+)$",
      ["ghcr.io/netbootxyz/netbootxyz"],
    ),
    customVersioning(
      // appname-1.2.3
      "^(?<compatibility>arcade|calculator|cast|draw-io|external-sites|importer|json-viewer|maps|pastebin|progress-bars|unzip)-(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)$",
      ["opencloudeu/web-extensions"],
    ),
    customVersioning(
      // 10.0.160-mongo8
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)$",
      ["ghcr.io/goofball222/unifi"],
    ),
    customVersioning(
      // hardcover-v0.4.20.91
      "^(?<compatibility>hardcover|softcover)-v(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)\\.(?<build>\\d+)$",
      ["ghcr.io/pennydreadful/bookshelf"],
    ),
    customVersioning(
      // component-1.2.3
      "^(?<compatibility>backend|frontend|fc-worker-api|fc-worker-celery)-(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)$",
      ["amrit3701/lens"],
    ),
    customVersioning(
      // slim-v1.12.2
      "^slim-v(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)$",
      ["itzcrazykns1337/vane"],
    ),
    customVersioning(
      // web-v2.9.2
      "^web-v(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)$",
      ["registry.gitlab.com/storyteller-platform/storyteller"],
    ),
    customVersioning(
      // 0.9.0(.x)?
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)(\\.(?<build>\\d+))?$",
      ["ghcr.io/kareadita/kavita"],
    ),
    customVersioning(
      // v1.0(.0)?
      "^v(?<major>\\d+)\\.(?<minor>\\d+)(\\.(?<patch>\\d+))?$",
      ["ghcr.io/retropex/bitcoin-truenas", "ghcr.io/sethforprivacy/p2pool"],
    ),
    customVersioning(
      // 1.0(.0)?
      "^(?<major>\\d+)\\.(?<minor>\\d+)(\\.(?<patch>\\d+))?$",
      ["ghcr.io/jellyfin/jellyfin"],
    ),
    customVersioning(
      // v0.22.0(-desktop)?
      // Upstream used CalVer tags (v2026.9.24) before going back to SemVer.
      // The major is capped at 3 digits so those old tags never match and
      // are not offered as "newer" than the SemVer releases.
      // The desktop variant is captured as "compatibility" so each image
      // stays on its own flavor.
      "^v(?<major>\\d{1,3})\\.(?<minor>\\d+)\\.(?<patch>\\d+)(-(?<compatibility>desktop))?$",
      ["nousresearch/hermes-agent"],
    ),
    customVersioning(
      // v0.1.7-alpha(.1)?
      "^v(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-alpha(\\.(?<build>\\d+))?$",
      ["ghcr.io/whiteassassins/ae-netscope"],
    ),
    customVersioning(
      // 6.5.2-81
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-(?<build>\\d+)$",
      ["ghcr.io/zammad/zammad"],
    ),
    customVersioning(
      // 151.0.7922.47-r1 (chrome version, plus a packaging revision).
      // "revision" only counts when "build" is also set, so the 4th chrome
      // digit has to be captured for the -rN part to affect ordering.
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)\\.(?<build>\\d+)-r(?<revision>\\d+)$",
      ["ghcr.io/karakeep-app/karakeep-chrome"],
    ),
    customVersioning(
      // 4.5.6 or 4.5.3.2, each with an optional "-full" variant.
      // The variant is captured as "compatibility" so a plain pin never
      // jumps to a -full tag. The ubuntu-* tags are intentionally skipped.
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)(\\.(?<build>\\d+))?(-(?<compatibility>full))?$",
      ["nicolargo/glances"],
    ),
    customVersioning(
      // build-1284
      "^build-(?<minor>\\d+)$",
      ["ghcr.io/silo-server/silo-server"],
    ),
    customVersioning(
      // latest-2026.10.1 (CalVer with the engine/browser variant as prefix).
      // Only the "latest" (WEBJS/chromium) variant is tracked, so the
      // noweb-*, gows-*, chrome-* and arm-* tags are never picked.
      "^(?<compatibility>latest)-(?<major>\\d{4})\\.(?<minor>\\d+)\\.(?<patch>\\d+)$",
      ["devlikeapro/waha"],
    ),
    customVersioning(
      // 0.1.0-beta.1 (beta tags only, stable releases are bumped manually).
      "^(?<major>\\d+)\\.(?<minor>\\d+)\\.(?<patch>\\d+)-beta\\.(?<build>\\d+)$",
      ["ghcr.io/prusa3d/prusa-connect"],
    ),
  ],
};

function customVersioning(versioningRegex, packages) {
  return {
    matchDatasources: ["docker"],
    versioning: `regex:${versioningRegex}`,
    matchPackageNames: packages,
  };
}
