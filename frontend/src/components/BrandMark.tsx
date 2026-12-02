import { useState } from "react";
import { BRAND } from "../lib/brand";

interface BrandMarkProps {
  /** Size classes for the mark itself, e.g. "h-7 w-7". */
  className?: string;
  /** Render the wordmark next to the mark. */
  withWordmark?: boolean;
  wordmarkClassName?: string;
}

/**
 * The product mark. Uses `BRAND.logo` when artwork is configured, and falls back
 * to a CSS monogram (first letter of the wordmark) so a rebrand never ships a
 * broken image while the new artwork is being prepared.
 */
export default function BrandMark({
  className = "h-7 w-7",
  withWordmark = false,
  wordmarkClassName = "font-display text-xl font-bold tracking-tight text-ink leading-none",
}: BrandMarkProps) {
  const [imageFailed, setImageFailed] = useState(false);
  const showImage = Boolean(BRAND.logo) && !imageFailed;

  return (
    <span className="flex min-w-0 items-center gap-2">
      {showImage ? (
        <img
          src={BRAND.logo}
          alt={BRAND.name}
          className={`${className} flex-shrink-0 object-contain`}
          onError={() => setImageFailed(true)}
        />
      ) : (
        <span
          aria-hidden="true"
          className={`${className} flex flex-shrink-0 items-center justify-center rounded-[9px] bg-ink font-display text-sm font-bold leading-none text-white`}
        >
          {BRAND.letters[0]}
        </span>
      )}
      {withWordmark && <span className={wordmarkClassName}>{BRAND.wordmark}</span>}
    </span>
  );
}
