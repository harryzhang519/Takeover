/* Evra public site: the settings to swap before launch.
 *
 * Everything else on the page comes from data.json (the public export).
 */
window.EVRA_SITE = Object.freeze({
  // Discord invite used by every "Join the Discord" button. Must start with https://.
  DISCORD_URL: "https://discord.gg/REPLACE-ME",

  // Office footage, relative to this folder, for example "media/office-16x9.mp4". The 16:9
  // recording plays everywhere, phones included; set a 9:16 cut to use it on phones instead.
  // Leave "" for none: with no footage (or a file that fails to load) the hero has no media frame.
  VIDEO_LANDSCAPE: "",
  VIDEO_PORTRAIT: "",
  VIDEO_POSTER: "",

  // Public address of the site, used for the canonical link. No trailing slash.
  SITE_URL: "https://evra.ai",

  // Affiliate disclosure printed in the footer.
  AFFILIATE_TEXT: "Affiliate disclosure: Evra may earn a commission from some sportsbook links. "
    + "This never changes which picks are posted. [Placeholder: replace before launch.]",

  // Where the public export is served from. Copy public_export/data.json next to index.html.
  DATA_URL: "data.json",
});
