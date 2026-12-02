/**
 * Product identity — the single source of truth for the UI.
 *
 * To rebrand: change the defaults below, or set the VITE_BRAND_* env vars at build
 * time. Nothing else in `src/` should hardcode the product name, the site URL or
 * the logo paths. See REBRANDING.md at the repo root.
 */

const env = (import.meta.env ?? {}) as Record<string, string | undefined>;

const NAME = env.VITE_BRAND_NAME?.trim() || "Proofwright";
const SITE_URL = (env.VITE_SITE_URL?.trim() || "https://axiomcv.site").replace(/\/+$/, "");

export const BRAND = {
  /** Display name, used in sentences and `<title>`. */
  name: NAME,
  /** All-caps form, used for the logo wordmark. */
  wordmark: NAME.toUpperCase(),
  /** Individual wordmark letters — loader/wordmark animations derive from this. */
  letters: NAME.toUpperCase().split(""),
  /** Product form used in prose; same as `name` unless overridden by env. */
  productName: env.VITE_BRAND_PRODUCT_NAME?.trim() || NAME,
  tagline: "Evidence over adjectives.",
  description:
    "Build truthful, ATS-friendly CVs, match them to real jobs, and practise interviews — with AI that refuses clichés.",
  /** Canonical site origin, no trailing slash. */
  siteUrl: SITE_URL,
  supportEmail: env.VITE_BRAND_SUPPORT_EMAIL?.trim() || "hello@axiomcv.site",
  /**
   * Logo file under `public/`. Currently the previous artwork, because no new
   * logo exists yet — drop the new file into `frontend/public/` and point
   * VITE_BRAND_LOGO at it to switch over. Empty string = CSS monogram.
   */
  logo: env.VITE_BRAND_LOGO ?? "/axiom(dark).png",
  /** Social/OG image. Also still the previous artwork until new art is made. */
  shareImage: env.VITE_BRAND_SHARE_IMAGE || `${SITE_URL}/axiom.png`,
  /** Abstract artwork with no wordmark, used for share/background surfaces. */
  backgroundImage: "/axiom_bg.png",
} as const;

/** Yields ["P","R",…,"PROOFWRIGHT"] — the wordmark spelling animation. */
export const SPELLING_SEQUENCE: readonly string[] = [...BRAND.letters, BRAND.wordmark];

/** Reserved width for the spelling animation, in `ch`. */
export const WORDMARK_WIDTH = `${BRAND.wordmark.length}ch`;
