import { BRAND } from "../../lib/brand";
import { SERVICE_CREDITS, TECH_STACK } from "../../lib/techStack";

/**
 * "Powered by" credit strip.
 *
 * Nominative use of third-party marks: the tools are named and linked as the real
 * building blocks of this product, with no sponsorship implied and an explicit
 * ownership disclaimer. Services whose brand terms forbid third-party logo use are
 * credited by name only — see the notes in `lib/techStack.tsx`.
 */
export default function PoweredBy() {
  return (
    <section aria-labelledby="powered-by-heading" className="border-b border-ash-border">
      <div className="mx-auto max-w-5xl px-5 py-10">
        <h2
          id="powered-by-heading"
          className="text-center text-[11px] font-semibold uppercase tracking-[0.22em] text-ink-muted"
        >
          Powered by
        </h2>

        <ul className="mt-6 flex flex-wrap items-center justify-center gap-x-7 gap-y-4">
          {TECH_STACK.map(({ name, href, Icon, color }) => (
            <li key={name}>
              <a
                href={href}
                target="_blank"
                rel="noopener noreferrer"
                title={`${name} — ${href}`}
                className="group flex items-center gap-2 text-ink-muted transition-colors hover:text-ink"
              >
                <Icon
                  role="img"
                  aria-label={`${name} logo`}
                  focusable="false"
                  className="h-5 w-5 transition-transform group-hover:scale-110"
                  style={{ color }}
                />
                <span className="text-xs font-medium">{name}</span>
              </a>
            </li>
          ))}
        </ul>

        <div className="mt-6 flex flex-wrap items-center justify-center gap-2">
          <span className="text-[10px] font-semibold uppercase tracking-[0.16em] text-ink-muted">
            Services
          </span>
          {SERVICE_CREDITS.map(({ name, href, note }) => (
            <a
              key={name}
              href={href}
              target="_blank"
              rel="noopener noreferrer"
              title={note}
              className="rounded-full border border-ash-border px-2.5 py-1 text-[11px] text-ink-muted transition-colors hover:border-ink/30 hover:text-ink"
            >
              {name}
            </a>
          ))}
        </div>

        <div className="mx-auto mt-5 max-w-2xl space-y-1.5 text-center text-[11px] leading-5 text-ink-muted">
          <p>
            Marks belong to their respective owners and are shown unmodified only to identify
            the tools {BRAND.productName} is built with. No endorsement, sponsorship or
            affiliation is implied. Logo shapes courtesy of Simple Icons (CC0 1.0).
          </p>
          <p>
            Groq, Adzuna, RapidAPI and Sendhiiv are named in text because their brand terms do
            not permit third-party logo use without permission.
          </p>
        </div>
      </div>
    </section>
  );
}
