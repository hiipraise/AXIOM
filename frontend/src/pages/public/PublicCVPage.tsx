import { useParams, Link, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useAnnouncement } from "../../context/announcement";
import { publicApi } from "../../api";
import { CVData } from "../../types";
import { Download, ArrowLeft, Globe, ImageIcon } from "lucide-react";
import { useState } from "react";
import { usePrintCV } from "../../hooks/usePrintCV";
import CVRenderer from "../../components/cv/CVRenderer";
import ShareCardModal from "../../components/cv/ShareCardModal";
import CVScaleWrapper from "../../components/cv/CVScaleWrapper";
import Seo from "../../components/Seo";

interface PublicCV {
  id: string;
  owner_username: string;
  title: string;
  data: CVData;
  theme: string;
  template: string;
}

export default function PublicCVPage() {
  const { username, slug } = useParams<{ username: string; slug: string }>();
  const navigate = useNavigate();
  const { bannerH } = useAnnouncement();
  const { printPublicCV, printJob, clearJob, isPrinting } = usePrintCV();
  const [showShareCard, setShowShareCard] = useState(false);

  const {
    data: cv,
    isLoading,
    error,
  } = useQuery<PublicCV>({
    queryKey: ["public-cv", username, slug],
    queryFn: () => publicApi.getCV(username!, slug!),
  });

  // Dynamic SEO for public CV page
  const seoTitle = cv ? `${cv.title} by @${cv.owner_username}` : "CV";
  const seoDesc = cv
    ? `View ${cv.title} CV created on Proofwright. ${cv.data.summary || "Professional CV."}`
    : "Public CV on Proofwright";

  if (isLoading)
    return (
      <>
        <Seo title="Loading..." noindex />
        <div className="min-h-screen bg-ash flex items-center justify-center">
          <p className="text-sm text-ink-muted animate-pulse">Loading CV…</p>
        </div>
      </>
    );
  if (error || !cv)
    return (
      <>
        <Seo title="CV not found" noindex />
        <div className="min-h-screen bg-ash flex flex-col items-center justify-center gap-3">
          <p className="text-sm text-ink">CV not found or not public</p>
          <Link to="/" className="text-xs text-ink-muted underline">
            Go home
          </Link>
        </div>
      </>
    );

  return (
    <div className="min-h-screen bg-ash">
      <div
        className="bg-white border-b border-ash-border px-4 sm:px-6 py-3 flex items-center justify-between sticky z-30"
        style={{
          top: bannerH,
          transition: "top 0.28s cubic-bezier(0.4,0,0.2,1)",
        }}
      >
        <div className="flex flex-wrap items-center gap-3">
          <button
            onClick={() => navigate(-1)}
            className="flex items-center gap-1.5 text-xs text-ink-muted hover:text-ink transition-colors"
          >
            <ArrowLeft size={13} /> Back
          </button>
          <span className="text-ash-border text-xs hidden sm:block">|</span>
          <span className="font-display font-bold text-ink text-sm hidden sm:block">
            Proofwright
          </span>
          <span className="text-ash-border text-xs hidden sm:block">|</span>
          <div className="flex items-center gap-1.5 text-xs text-ink-muted">
            <Globe size={12} />
            <Link
              to={`/profile/${username}`}
              className="hover:text-ink transition-colors"
            >
              @{username}
            </Link>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowShareCard(true)}
            className="flex items-center gap-1.5 px-3 sm:px-4 py-2 border border-ash-border text-ink-muted text-xs rounded-lg hover:bg-ash hover:text-ink transition-colors"
          >
            <ImageIcon size={13} />
            <span className="hidden sm:inline">Share card</span>
          </button>
          <button
            onClick={() => printPublicCV(username!, slug!)}
            disabled={isPrinting}
            className="flex items-center gap-1.5 px-3 sm:px-4 py-2 bg-ink text-white text-xs rounded-lg hover:bg-ink-light disabled:opacity-50 transition-colors"
          >
            <Download size={13} />
            <span className="hidden sm:inline">
              {isPrinting ? "Preparing…" : "Download PDF"}
            </span>
            <span className="sm:hidden">PDF</span>
          </button>
        </div>
      </div>

      {/* CV content — fills the screen width then scales on mobile */}
      <main
        className="max-w-[700px] mx-auto my-6 sm:my-8 bg-white shadow-sm rounded-xl overflow-hidden"
        style={{ paddingTop: `calc(1.5rem + ${bannerH}px)` }}
      >
        <CVScaleWrapper>
          <CVRenderer
            cvData={cv.data}
            theme={cv.theme || "minimal"}
            template={cv.template || "standard"}
          />
        </CVScaleWrapper>
      </main>

      <ShareCardModal
        open={showShareCard}
        onClose={() => setShowShareCard(false)}
        fullName={cv.data.personal_info?.full_name || ''}
        jobTitle={cv.data.personal_info?.job_title || ''}
        summary={cv.data.summary || ''}
        skills={cv.data.skills || []}
        location={cv.data.personal_info?.location || ''}
        publicUrl={`${typeof window !== 'undefined' ? window.location.origin : ''}/cv/${username}/${slug}`}
        username={username || ''}
      />
    </div>
  );
}
