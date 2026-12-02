import { BRAND } from "../../lib/brand";
import { SERVICE_CREDITS, TECH_STACK } from "../../lib/techStack";

/**
 * "Powered by" credit strip. Nominative use of third-party marks: the tools are
 * named and linked as the real building blocks of this product, with no
 * sponsorship implied and an explicit ownership disclaimer.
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
                  aria-hidden="true"
                  focusable="false"
                  className="h-5 w-5 transition-transform group-hover:scale-110"
                  style={{ color }}
                />
                <span className="text-xs font-medium">{name}</span>
              </a>
            </li>
          ))}
        </ul>

        <div className="mx-auto mt-6 max-w-2xl space-y-1.5 text-center text-[11px] leading-5 text-ink-muted">
          <p>Hosted services: {SERVICE_CREDITS.join(" · ")}.</p>
          <p>
            All product names, logos and brands are the property of their respective owners and are
            shown only to identify the tools {BRAND.productName} is built with. No endorsement,
            sponsorship or affiliation is implied.
          </p>
        </div>
      </div>
    </section>
  );
}
