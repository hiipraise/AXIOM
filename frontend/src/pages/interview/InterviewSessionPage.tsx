import { FormEvent, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, CheckCircle2, Send, Star, Target } from "lucide-react";
import toast from "react-hot-toast";
import { interviewApi } from "../../api";
import { InterviewFeedback, InterviewSessionDetail } from "../../types";
import QuestionPlayer from "../../components/interview/QuestionPlayer";
import SelfRecordingPanel from "../../components/interview/SelfRecordingPanel";
import VoiceCapturePanel from "../../components/interview/VoiceCapturePanel";
import VoiceModeToggle from "../../components/interview/VoiceModeToggle";

function ScorePill({ label, value }: { label: string; value: number }) {
  return <span className="rounded-full bg-ash px-3 py-1 text-xs text-ink-muted">{label}: <b className="text-ink">{value}/10</b></span>;
}

function FeedbackCard({ feedback }: { feedback: InterviewFeedback }) {
  return (
    <div className="mt-3 rounded-2xl border border-ash-border bg-white p-4">
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <span className="badge bg-ink text-white">Overall {feedback.overall_score}/100</span>
        <ScorePill label="Clarity" value={feedback.score.clarity} />
        <ScorePill label="Specificity" value={feedback.score.specificity} />
        <ScorePill label="Evidence" value={feedback.score.evidence} />
        <ScorePill label="Length" value={feedback.score.length} />
      </div>
      <div className="grid gap-3 text-sm md:grid-cols-2">
        <p><b className="text-ink">Strong:</b> <span className="text-ink-muted">{feedback.what_was_strong}</span></p>
        <p><b className="text-ink">Vague:</b> <span className="text-ink-muted">{feedback.what_was_vague}</span></p>
        <p><b className="text-ink">Improve:</b> <span className="text-ink-muted">{feedback.suggested_improvement}</span></p>
      </div>
    </div>
  );
}
import Seo from "../../components/Seo";

export default function InterviewSessionPage() {
  const { sessionId = "" } = useParams();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [answer, setAnswer] = useState("");
  const [voiceMode, setVoiceMode] = useState(() => localStorage.getItem("axiom_voice_mode") === "true");
  const [recordMode, setRecordMode] = useState(false);
  const [recordedBlob, setRecordedBlob] = useState<Blob | null>(null);

  const { data: session, isLoading } = useQuery<InterviewSessionDetail>({
    queryKey: ["interview-session", sessionId],
    queryFn: () => interviewApi.session(sessionId),
    enabled: !!sessionId,
  });

  const pendingQuestion = useMemo(
    () => session?.messages.find((message) => !message.answer),
    [session],
  );

  const answerMutation = useMutation({
    mutationFn: async () => {
      // Upload recording first if exists
      if (recordedBlob) {
        const file = new File([recordedBlob], "interview-recording.webm", { type: "video/webm" });
        await interviewApi.uploadRecording(sessionId, file);
        setRecordedBlob(null);
      }
      return interviewApi.answer(sessionId, answer.trim());
    },
    onSuccess: async (data) => {
      setAnswer("");
      await qc.invalidateQueries({ queryKey: ["interview-session", sessionId] });
      await qc.invalidateQueries({ queryKey: ["interview-sessions"] });
      if (data.done) navigate(`/interview/${sessionId}/review`);
    },
    onError: () => toast.error("Could not submit answer"),
  });

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!answer.trim()) return;
    answerMutation.mutate();
  };

  const setVoiceModePersisted = (value: boolean) => {
    setVoiceMode(value);
    localStorage.setItem("axiom_voice_mode", String(value));
  };

  // Declared before the early return below: hooks must run in the same order on
  // every render, including the loading/empty state.
  const exitMutation = useMutation({
    mutationFn: () => interviewApi.pauseSession(sessionId),
    onSuccess: () => {
      toast.success("Session saved. Resume anytime from your interview list.");
      navigate("/interview");
    },
    onError: () => toast.error("Failed to save session"),
  });

  if (isLoading || !session) return <div className="p-8">Loading interview...</div>;

  const progressPct = session.question_count
    ? Math.round((session.answered_count / session.question_count) * 100)
    : 0;

  // use_star comes from the backend — typed as optional on InterviewSessionDetail
  const useStar = (session as InterviewSessionDetail & { use_star?: boolean }).use_star;

  const handleExit = () => {
    exitMutation.mutate();
  };

  if (session.status === "paused") {
    return (
      <div className="min-h-screen bg-ash p-8">
        <div className="mx-auto max-w-2xl rounded-3xl bg-white p-8 text-center shadow-sm">
          <p className="mb-2 text-xs uppercase tracking-[0.18em] text-ink-muted">Session paused</p>
          <h1 className="font-display text-2xl font-bold text-ink">{session.job_title || "Interview practice"}</h1>
          <p className="mt-2 text-sm text-ink-muted">{session.answered_count}/{session.question_count} questions answered</p>
          <div className="mt-6 flex justify-center gap-3">
            <button className="btn-primary" onClick={() => navigate(`/interview/${sessionId}`)}>Resume</button>
            <button className="btn-secondary" onClick={() => navigate("/interview")}>Back to list</button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-ash">
      <Seo title="Interview Session" noindex />
      {/* 9b: Floating progress pill — always visible at the top */}
      <div className="sticky top-0 z-10 border-b border-ash-border bg-white/90 px-4 py-2 backdrop-blur">
        <div className="mx-auto flex max-w-4xl items-center gap-3">
          <span className="text-xs text-ink-muted">
            Q{session.answered_count + 1}/{session.question_count}
          </span>
          <div className="h-1 flex-1 overflow-hidden rounded-full bg-ash">
            <div
              className="h-full rounded-full bg-ink transition-all duration-300"
              style={{ width: `${progressPct}%` }}
            />
          </div>
          <span className="font-mono text-xs text-ink-muted">{progressPct}%</span>
          <button
            className="rounded-lg border border-ash-border px-2 py-1 text-xs text-ink-muted hover:bg-ash"
            onClick={handleExit}
            disabled={exitMutation.isPending}
          >
            {exitMutation.isPending ? "Saving..." : "Exit"}
          </button>
        </div>
      </div>

      <div className="mx-auto max-w-4xl px-4 py-6 lg:py-10">
        <button className="btn-ghost mb-4" onClick={() => navigate(-1)}><ArrowLeft size={14} /> Back</button>
        <div className="mb-6 rounded-3xl bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <p className="text-xs uppercase tracking-[0.18em] text-ink-muted">Live mock interview</p>
              <h1 className="font-display text-3xl font-bold text-ink">{session.job_title || "Interview practice"}</h1>
              <p className="mt-1 text-sm text-ink-muted">{session.company || "Pasted role"} · {session.mode} · {session.answered_count}/{session.question_count} answered</p>
            </div>
            {session.status === "completed" && <Link className="btn-primary" to={`/interview/${session.id}/review`}><CheckCircle2 size={15} /> Review</Link>}
          </div>
          {/* Inline progress bar kept for context — the sticky pill above is the primary indicator */}
          <div className="mt-5">
            <div className="h-1.5 overflow-hidden rounded-full bg-ash">
              <div
                className="h-full rounded-full bg-ink transition-all"
                style={{ width: `${progressPct}%` }}
              />
            </div>
            <p className="mt-2 text-xs text-ink-muted">
              {session.answered_count}/{session.question_count} questions answered
            </p>
          </div>
        </div>

        <div className="mb-5">
          <VoiceModeToggle enabled={voiceMode} onChange={setVoiceModePersisted} />
        </div>

        <div className="space-y-5">
          {session.messages.map((message, index) => (
            <article key={message.id} className="rounded-3xl border border-ash-border bg-white p-5">
              <p className="mb-2 flex items-center gap-2 text-xs uppercase tracking-[0.16em] text-ink-muted"><Target size={13} /> Question {index + 1}</p>
              {voiceMode ? (
                <QuestionPlayer question={message.question} autoPlay={!message.answer} />
              ) : (
                <p className="text-lg font-medium leading-7 text-ink">{message.question}</p>
              )}
              {message.answer && <div className="mt-4 rounded-2xl bg-ash p-4 text-sm leading-6 text-ink"><b>Your answer:</b> {message.answer}</div>}
              {message.feedback && <FeedbackCard feedback={message.feedback} />}
            </article>
          ))}
        </div>

        {pendingQuestion && session.status !== "completed" && (
          <form onSubmit={submit} className="sticky bottom-0 mt-6 rounded-t-3xl border border-ash-border bg-white p-4 shadow-lg">
            <div className="mb-3 flex items-center justify-between">
              <label className="label !mb-0">Your answer</label>
              <label className="flex cursor-pointer items-center gap-2 text-xs text-ink-muted">
                <input
                  type="checkbox"
                  checked={recordMode}
                  onChange={(e) => setRecordMode(e.target.checked)}
                  className="rounded border-ash-border"
                />
                Video record answer
              </label>
            </div>
            {recordMode && (
              <div className="mb-3">
                <SelfRecordingPanel onRecordingComplete={setRecordedBlob} />
              </div>
            )}
            {voiceMode ? (
              <VoiceCapturePanel value={answer} onChange={setAnswer} />
            ) : (
              <textarea
                className="input min-h-[140px]"
                value={answer}
                onChange={(event) => setAnswer(event.target.value)}
                placeholder="Answer out loud, then paste or type your best version here. Aim for Situation, Task, Action, Result."
              />
            )}
            {/* 9c: STAR mode reminder — only shown when the session was started with use_star on */}
            {useStar && (
              <p className="mt-2 flex items-center gap-1.5 text-xs text-ink-muted">
                <Star size={11} /> STAR mode: Situation → Task → Action → Result
              </p>
            )}
            <div className="mt-3 flex items-center justify-between gap-3">
              <p className="text-xs text-ink-muted">You'll get feedback before the next question.</p>
              <button className="btn-primary" disabled={answerMutation.isPending || !answer.trim()}>
                <Send size={15} /> {answerMutation.isPending ? "Scoring..." : "Submit answer"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}