/* Evra public site: the settings to swap before launch.
 *
 * Everything else on the page comes from data.json (the public export).
 */
window.EVRA_SITE = Object.freeze({
  // Discord invite used by every "Join the Discord" button. Must start with https://.
  DISCORD_URL: "https://discord.gg/REPLACE-ME",

  // Public address of the site, used for the canonical link. No trailing slash.
  SITE_URL: "https://evra.ai",

  // Affiliate disclosure printed in the footer.
  AFFILIATE_TEXT: "Affiliate disclosure: Evra may earn a commission from some sportsbook links. "
    + "This never changes which picks are posted. [Placeholder: replace before launch.]",

  // Where the public export is served from, relative to this folder. The desk writes
  // site/data/data.json every time it writes public_export/data.json (docs/public-site.md).
  DATA_URL: "data/data.json",
});
