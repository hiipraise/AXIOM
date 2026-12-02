import type { SVGProps } from "react";
import type { IconType } from "react-icons";
import {
  SiFastapi,
  SiMongodb,
  SiPython,
  SiReact,
  SiTailwindcss,
  SiTypescript,
  SiVite,
} from "react-icons/si";

/**
 * The tools this product is actually built with, for the "Powered by" strip.
 *
 * Legal note: these are nominative, descriptive uses — we name real dependencies
 * of our stack, we do not imply sponsorship or endorsement, the marks are the
 * official Simple Icons (CC0 1.0) shapes drawn unmodified in their brand colours,
 * and the strip carries an explicit ownership disclaimer. Keep it that way: do
 * not recolour or redraw the marks, do not use them as our own logo, and only
 * list a tool here if the shipped code really uses it.
 */

/**
 * Playwright is not in the shipped `react-icons` set, so its official Simple
 * Icons path is inlined here (CC0 1.0, shape unmodified, brand colour applied via
 * `currentColor`). It renders the CV/cover-letter PDFs.
 */
const PlaywrightIcon = ((props: SVGProps<SVGSVGElement>) => (
  <svg viewBox="0 0 24 24" fill="currentColor" {...props}>
    <path d="M23.996 7.462c-.056.837-.257 2.135-.716 3.85-.995 3.715-4.27 10.874-10.42 9.227-6.15-1.65-5.407-9.487-4.412-13.201.46-1.716.934-2.94 1.305-3.694.42-.853.846-.289 1.815.523.684.573 2.41 1.791 5.011 2.488 2.601.697 4.706.506 5.583.352 1.245-.219 1.897-.494 1.834.455Zm-9.807 3.863s-.127-1.819-1.773-2.286c-1.644-.467-2.613 1.04-2.613 1.04Zm4.058 4.539-7.769-2.172s.446 2.306 3.338 3.153c2.862.836 4.43-.98 4.43-.981Zm2.701-2.51s-.13-1.818-1.773-2.286c-1.644-.469-2.612 1.038-2.612 1.038ZM8.57 18.23c-4.749 1.279-7.261-4.224-8.021-7.08C.197 9.831.044 8.832.003 8.188c-.047-.73.455-.52 1.415-.354.677.118 2.3.261 4.308-.28a11.28 11.28 0 0 0 2.41-.956c-.058.197-.114.4-.17.61-.433 1.618-.827 4.055-.632 6.426-1.976.732-2.267 2.423-2.267 2.423l2.524-.715c.227 1.002.6 1.987 1.15 2.838a5.914 5.914 0 0 1-.171.049Zm-4.188-6.298c1.265-.333 1.363-1.631 1.363-1.631l-3.374.888s.745 1.076 2.01.743Z" />
  </svg>
)) as unknown as IconType;

export interface TechEntry {
  name: string;
  href: string;
  Icon: IconType;
  /** Official brand colour. */
  color: string;
}

export const TECH_STACK: readonly TechEntry[] = [
  { name: "Python", href: "https://www.python.org", Icon: SiPython, color: "#3776AB" },
  { name: "FastAPI", href: "https://fastapi.tiangolo.com", Icon: SiFastapi, color: "#009688" },
  { name: "MongoDB", href: "https://www.mongodb.com", Icon: SiMongodb, color: "#47A248" },
  { name: "React", href: "https://react.dev", Icon: SiReact, color: "#61DAFB" },
  { name: "TypeScript", href: "https://www.typescriptlang.org", Icon: SiTypescript, color: "#3178C6" },
  { name: "Vite", href: "https://vite.dev", Icon: SiVite, color: "#646CFF" },
  { name: "Tailwind CSS", href: "https://tailwindcss.com", Icon: SiTailwindcss, color: "#06B6D4" },
  { name: "Playwright", href: "https://playwright.dev", Icon: PlaywrightIcon, color: "#2EAD33" },
] as const;

export interface ServiceCredit {
  name: string;
  href: string;
  /** Why this service is credited by name instead of with its mark. */
  note: string;
}

/**
 * Runtime services. These are deliberately text badges, not logos: their brand
 * terms do not allow a third party to display their marks without permission.
 * - Groq's Trademark Policy: marks need prior written permission; only
 *   nominative references to the name are allowed.
 * - RapidAPI's terms: marks may not be used without prior written consent.
 * - Adzuna's API terms: attribution is the word "Adzuna" (hyperlinked), not the logo.
 * - Sendhiiv publishes no third-party mark licence at all.
 */
export const SERVICE_CREDITS: readonly ServiceCredit[] = [
  {
    name: "Groq",
    href: "https://groq.com",
    note: "Groq's trademark policy permits name references but requires written permission for its marks.",
  },
  {
    name: "Adzuna",
    href: "https://www.adzuna.co.uk",
    note: "Adzuna's API terms ask for the word \"Adzuna\" as attribution rather than its logo.",
  },
  {
    name: "RapidAPI",
    href: "https://rapidapi.com",
    note: "RapidAPI's terms prohibit use of its marks without prior written consent.",
  },
  {
    name: "Sendhiiv",
    href: "https://sendhiiv.com",
    note: "Sendhiiv publishes no third-party logo licence, so it is credited by name only.",
  },
];
