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
 * official Simple Icons shapes drawn unmodified in their brand colours, and the
 * strip carries an explicit ownership disclaimer. Keep it that way: do not
 * recolour or redraw the marks, do not use them as our own logo, and only list a
 * tool here if the shipped code really uses it.
 */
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
] as const;

/** Services used at runtime. Named in text only — see the note above. */
export const SERVICE_CREDITS: readonly string[] = [
  "Groq",
  "Adzuna",
  "RapidAPI",
];
