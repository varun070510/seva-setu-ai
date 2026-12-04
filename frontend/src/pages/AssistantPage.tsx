import React, { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Activity,
  Bot,
  CheckCircle2,
  ExternalLink,
  HelpCircle,
  Landmark,
  Loader2,
  Mic,
  MicOff,
  Send,
  ShieldAlert,
  Sparkles,
  Square,
  Volume2,
} from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, CardHeader } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { t } from "../i18n/translations";
import { AgentRunResponse, ChatMessage, DemoScenario, SupportedLanguage } from "../types";

interface LocalChatTurn {
  id: string;
  role: "user" | "assistant";
  content: string;
  agentRun?: Partial<AgentRunResponse> | null;
}

interface SpeechRecognitionInstance {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((event: any) => void) | null;
  onerror: ((event: any) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

const SPEECH_LANG_MAP: Record<SupportedLanguage, string> = {
  en: "en-IN",
  kn: "kn-IN",
  hi: "hi-IN",
};

export const AssistantPage: React.FC = () => {
  const { user, language } = useAuth();
  const [searchParams] = useSearchParams();
  const [input, setInput] = useState(searchParams.get("q") || "");
  const [turns, setTurns] = useState<LocalChatTurn[]>([]);
  const [scenarios, setScenarios] = useState<DemoScenario[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [bhashiniConfigured, setBhashiniConfigured] = useState(false);
  const [bhashiniMsg, setBhashiniMsg] = useState<string>("");

  const [listening, setListening] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [autoSendVoice, setAutoSendVoice] = useState(true);
  const [autoSpeakReply, setAutoSpeakReply] = useState(true);
  const [speakingId, setSpeakingId] = useState<string | null>(null);

  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);

  const speechApiAvailable =
    typeof window !== "undefined" &&
    Boolean((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition);
  const ttsAvailable = typeof window !== "undefined" && "speechSynthesis" in window;

  useEffect(() => {
    api.get<DemoScenario[]>("/api/demo-scenarios").then((res) => setScenarios(res.data)).catch(() => {});
    api
      .get("/api/translation/status")
      .then((res) => {
        setBhashiniConfigured(Boolean(res.data?.configured));
        setBhashiniMsg(res.data?.message || "");
      })
      .catch(() => {});

    if (user) {
      api
        .get<ChatMessage[]>("/api/chat/history")
        .then((res) => {
          setTurns(
            res.data.map((m) => ({
              id: m.id,
              role: m.role,
              content: m.content,
              agentRun: m.structured_payload || undefined,
            }))
          );
        })
        .catch(() => {});
    }

    return () => {
      recognitionRef.current?.stop();
      if (ttsAvailable) {
        window.speechSynthesis.cancel();
      }
    };
  }, [user, ttsAvailable]);

  const submitQuery = async (
    messageText: string,
    profileOverride?: Record<string, unknown>,
    fromVoice = false
  ) => {
    const trimmed = messageText.trim();
    if (!trimmed || loading) return;

    setError(null);
    const userTurnId = `u-${Date.now()}`;
    setTurns((prev) => [...prev, { id: userTurnId, role: "user", content: trimmed }]);
    setInput("");
    setLoading(true);

    try {
      let assistantTurnId = "";
      let assistantText = "";
      if (user) {
        const res = await api.post<{ message: ChatMessage; agent_run: AgentRunResponse }>("/api/chat", {
          message: trimmed,
          language,
          session_id: "default",
          profile_override: profileOverride,
        });
        assistantTurnId = res.data.message.id;
        assistantText = res.data.agent_run.roadmap_summary;
        setTurns((prev) => [
          ...prev,
          {
            id: assistantTurnId,
            role: "assistant",
            content: assistantText,
            agentRun: res.data.agent_run,
          },
        ]);
      } else {
        const res = await api.post<AgentRunResponse>("/api/agents/run", {
          message: trimmed,
          language,
          profile_override: profileOverride,
          save_recommendations: false,
        });
        assistantTurnId = res.data.run_id;
        assistantText = res.data.roadmap_summary;
        setTurns((prev) => [
          ...prev,
          {
            id: assistantTurnId,
            role: "assistant",
            content: assistantText,
            agentRun: res.data,
          },
        ]);
      }

      if (fromVoice && autoSpeakReply && ttsAvailable && assistantText) {
        toggleReadAloud(assistantTurnId, assistantText);
      }
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to execute multi-agent assistant pipeline.");
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    submitQuery(input);
  };

  const stopVoiceCapture = () => {
    recognitionRef.current?.stop();
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.stop();
    }
    setListening(false);
  };

  const startVoiceCapture = async () => {
    setError(null);
    if (listening) {
      stopVoiceCapture();
      return;
    }

    // Path 1: Server-side BHASHINI ULCA ASR when credentials are configured
    if (bhashiniConfigured && navigator.mediaDevices?.getUserMedia) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        const recorder = new MediaRecorder(stream);
        audioChunksRef.current = [];
        recorder.ondataavailable = (ev) => {
          if (ev.data.size > 0) audioChunksRef.current.push(ev.data);
        };
        recorder.onstop = async () => {
          stream.getTracks().forEach((tr) => tr.stop());
          const blob = new Blob(audioChunksRef.current, { type: "audio/webm" });
          if (blob.size === 0) return;
          setTranscribing(true);
          try {
            const fd = new FormData();
            fd.append("audio", blob, "voice.webm");
            fd.append("language", language);
            const res = await api.post<{ transcript: string }>("/api/voice/transcribe", fd);
            const text = res.data.transcript?.trim() || "";
            if (text) {
              setInput(text);
              if (autoSendVoice) {
                await submitQuery(text, undefined, true);
              }
            } else {
              setError("No speech detected in audio recording.");
            }
          } catch (err: any) {
            setError(err?.response?.data?.detail || "BHASHINI transcription failed.");
          } finally {
            setTranscribing(false);
          }
        };
        mediaRecorderRef.current = recorder;
        recorder.start();
        setListening(true);
      } catch {
        setError("Microphone access denied. Please allow microphone permission in your browser.");
      }
      return;
    }

    // Path 2: Native browser Web Speech API (Chrome / Edge / Safari)
    const SpeechRecCtor =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecCtor) {
      setError(
        "Browser Speech Recognition is unavailable in this browser and BHASHINI credentials are not configured in .env."
      );
      return;
    }

    try {
      const rec: SpeechRecognitionInstance = new SpeechRecCtor();
      rec.lang = SPEECH_LANG_MAP[language] || "en-IN";
      rec.continuous = false;
      rec.interimResults = true;

      let finalTranscript = "";
      rec.onresult = (event: any) => {
        let interim = "";
        for (let i = event.resultIndex; i < event.results.length; i += 1) {
          const piece = event.results[i][0]?.transcript || "";
          if (event.results[i].isFinal) {
            finalTranscript += piece;
          } else {
            interim += piece;
          }
        }
        const display = (finalTranscript || interim).trim();
        if (display) {
          setInput(display);
        }
      };

      rec.onerror = (event: any) => {
        setListening(false);
        if (event?.error === "not-allowed" || event?.error === "service-not-allowed") {
          setError("Microphone access blocked. Allow microphone permission in your browser address bar.");
        } else if (event?.error === "no-speech") {
          setError("No speech detected. Click the microphone and speak clearly.");
        } else {
          setError(`Voice recognition error: ${event?.error || "unknown error"}`);
        }
      };

      rec.onend = () => {
        setListening(false);
        const text = finalTranscript.trim();
        if (text && autoSendVoice) {
          submitQuery(text, undefined, true);
        }
      };

      recognitionRef.current = rec;
      rec.start();
      setListening(true);
    } catch {
      setListening(false);
      setError("Could not start browser voice recognition.");
    }
  };

  const toggleReadAloud = (turnId: string, text: string) => {
    if (!ttsAvailable) return;
    if (speakingId === turnId) {
      window.speechSynthesis.cancel();
      setSpeakingId(null);
      return;
    }
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = SPEECH_LANG_MAP[language] || "en-IN";
    utter.onend = () => setSpeakingId(null);
    utter.onerror = () => setSpeakingId(null);
    setSpeakingId(turnId);
    window.speechSynthesis.speak(utter);
  };

  return (
    <AppShell>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-[#0F2744] flex items-center gap-2">
            <Bot className="h-6 w-6 text-teal-600" />
            AI Citizen Service Assistant
          </h1>
          <p className="text-sm text-slate-600">
            Powered by LangGraph 6-Agent Supervisor, Qdrant RAG, and Deterministic Rule Evaluation.
          </p>
        </div>
        {!user && (
          <Link to="/auth">
            <Button variant="outline" size="sm">Sign in to save chat & progress</Button>
          </Link>
        )}
      </div>

      {/* Suggested Demo Scenarios */}
      <Card>
        <CardHeader className="py-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
              <Sparkles className="h-3.5 w-3.5 text-teal-600" />
              Try Real-World Citizen Scenarios (or Ambiguous Query Test)
            </span>
            <span className="text-[11px] text-slate-400">One-click multi-agent demo</span>
          </div>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2 py-3">
          <button
            type="button"
            onClick={() => submitQuery("I need a scholarship.")}
            className="rounded-full border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-800 hover:bg-amber-100"
          >
            Test Missing Info: "I need a scholarship."
          </button>
          <button
            type="button"
            onClick={() => submitQuery("How can I apply for an income certificate in Karnataka?")}
            className="rounded-full border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-800 hover:bg-blue-100"
          >
            Income Certificate (Karnataka / Nadakacheri)
          </button>
          <button
            type="button"
            onClick={() => submitQuery("I am a college student in Kerala. Help me find government scholarships.")}
            className="rounded-full border border-teal-200 bg-teal-50 px-3 py-1.5 text-xs font-semibold text-teal-800 hover:bg-teal-100"
          >
            Kerala College Scholarships
          </button>
          {scenarios.map((sc) => (
            <button
              key={sc.id}
              type="button"
              onClick={() => submitQuery(sc.prompt, sc.profile)}
              className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 hover:border-teal-400 hover:bg-teal-50 hover:text-teal-900"
            >
              {sc.title}
            </button>
          ))}
        </CardContent>
      </Card>

      {error && <Alert variant="danger">{error}</Alert>}

      {/* Chat Conversation Feed */}
      <Card className="min-h-[420px] flex flex-col">
        <CardContent className="flex-1 space-y-5 overflow-y-auto p-6">
          {turns.length === 0 && (
            <div className="py-12 text-center space-y-3">
              <Bot className="mx-auto h-10 w-10 text-teal-600" />
              <h3 className="font-bold text-[#0F2744]">Describe Your Situation in Plain Language</h3>
              <p className="mx-auto max-w-lg text-sm text-slate-500">
                Example: "I am a 20-year-old engineering student from Karnataka. My family's annual income is ₹1.5 lakh. I need financial assistance for my education."
              </p>
            </div>
          )}

          {turns.map((turn) => (
            <div
              key={turn.id}
              className={`flex flex-col ${turn.role === "user" ? "items-end" : "items-start"}`}
            >
              <div
                className={`max-w-3xl rounded-2xl px-4 py-3 text-sm whitespace-pre-line ${
                  turn.role === "user"
                    ? "bg-[#0F2744] text-white"
                    : "border border-slate-200 bg-slate-50 text-slate-800"
                }`}
              >
                <div>{turn.content}</div>
                {turn.role === "assistant" && ttsAvailable && (
                  <button
                    type="button"
                    onClick={() => toggleReadAloud(turn.id, turn.content)}
                    className="mt-2 inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-600 hover:bg-slate-100"
                  >
                    {speakingId === turn.id ? (
                      <>
                        <Square className="h-3 w-3 text-rose-600" /> Stop Audio
                      </>
                    ) : (
                      <>
                        <Volume2 className="h-3 w-3 text-teal-600" /> Listen ({SPEECH_LANG_MAP[language]})
                      </>
                    )}
                  </button>
                )}
              </div>

              {/* Structured Multi-Agent Breakdown */}
              {turn.role === "assistant" && turn.agentRun && (
                <div className="mt-3 w-full max-w-4xl space-y-3">
                  {/* Metadata Bar */}
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    {turn.agentRun.intent && (
                      <Badge variant="info">Intent: {turn.agentRun.intent}</Badge>
                    )}
                    {turn.agentRun.llm_provider_used && (
                      <Badge variant="default">Engine: {turn.agentRun.llm_provider_used}</Badge>
                    )}
                    {turn.agentRun.total_execution_time_ms && (
                      <Badge variant="teal">{turn.agentRun.total_execution_time_ms} ms</Badge>
                    )}
                    {turn.agentRun.run_id && (
                      <Link
                        to={`/inspector?runId=${turn.agentRun.run_id}`}
                        className="inline-flex items-center gap-1 rounded-full border border-teal-200 bg-teal-50 px-2.5 py-0.5 font-semibold text-teal-700 hover:bg-teal-100"
                      >
                        <Activity className="h-3 w-3" />
                        Inspect 6-Agent Trace
                      </Link>
                    )}
                  </div>

                  {/* Follow-up Questions when info missing */}
                  {turn.agentRun.follow_up_questions && turn.agentRun.follow_up_questions.length > 0 && (
                    <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-3.5 text-xs text-amber-950 space-y-2">
                      <div className="font-bold flex items-center gap-1.5">
                        <HelpCircle className="h-4 w-4 text-amber-700" />
                        Helpful Follow-Up Details Needed
                      </div>
                      <ul className="list-disc pl-5 space-y-1">
                        {turn.agentRun.follow_up_questions.map((q, idx) => (
                          <li key={idx}>{q}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Scheme Recommendation Cards */}
                  {turn.agentRun.recommendations && turn.agentRun.recommendations.length > 0 && (
                    <div className="grid gap-3 md:grid-cols-2">
                      {turn.agentRun.recommendations.map((rec) => (
                        <div
                          key={rec.scheme_id}
                          className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-2.5"
                        >
                          <div className="flex items-start justify-between gap-2">
                            <Link
                              to={`/schemes/${rec.scheme_id}`}
                              className="font-bold text-sm text-[#0F2744] hover:underline"
                            >
                              {rec.scheme_name}
                            </Link>
                            <Badge variant={rec.eligibility_status === "PASS" ? "success" : "warning"}>
                              {rec.eligibility_status}
                            </Badge>
                          </div>
                          <div className="text-xs text-slate-500">
                            {rec.government_level} • {rec.department}
                          </div>
                          <p className="text-xs text-slate-700">{rec.benefits}</p>
                          <p className="rounded-lg bg-slate-50 p-2 text-xs text-slate-600">
                            {rec.explanation}
                          </p>
                          {rec.missing_documents.length > 0 && (
                            <div className="text-xs">
                              <span className="font-semibold text-slate-700">Documents to prepare:</span>{" "}
                              <span className="text-slate-600">
                                {rec.missing_documents.slice(0, 3).join("; ")}
                              </span>
                            </div>
                          )}
                          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2 text-[11px]">
                            <span className="flex items-center gap-1 text-emerald-700 font-medium">
                              <CheckCircle2 className="h-3 w-3" /> Verified {rec.last_verified_at}
                            </span>
                            <div className="flex gap-3">
                              <a
                                href={rec.source_url}
                                target="_blank"
                                rel="noreferrer"
                                className="text-slate-600 hover:underline"
                              >
                                Source
                              </a>
                              <a
                                href={rec.application_url}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:underline"
                              >
                                Apply Officially <ExternalLink className="h-3 w-3" />
                              </a>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Connected Official Government Portals & Gateways */}
                  {turn.agentRun.connected_portals && turn.agentRun.connected_portals.length > 0 && (
                    <div className="space-y-2">
                      <div className="text-xs font-bold uppercase tracking-wider text-[#0F2744] flex items-center gap-1.5">
                        <Landmark className="h-3.5 w-3.5 text-teal-600" />
                        Connected Government Applications & Portals
                      </div>
                      <div className="grid gap-3 md:grid-cols-2">
                        {turn.agentRun.connected_portals.map((portal) => (
                          <div
                            key={portal.id}
                            className="rounded-xl border border-blue-200/80 bg-blue-50/40 p-3.5 space-y-1.5 text-xs"
                          >
                            <div className="flex items-start justify-between gap-2">
                              <span className="font-bold text-[#0F2744]">{portal.name}</span>
                              <Badge variant="info">{portal.government_level}</Badge>
                            </div>
                            <div className="text-slate-500">{portal.department}</div>
                            <p className="text-slate-700">{portal.description}</p>
                            {portal.procedure_steps && (
                              <div className="rounded-lg bg-white p-2 text-slate-600 border border-blue-100">
                                {portal.procedure_steps}
                              </div>
                            )}
                            <div className="flex items-center justify-between pt-1">
                              <span className="text-[11px] text-slate-500">
                                {portal.integration_mode} • Verified {portal.last_verified_at}
                              </span>
                              <a
                                href={portal.official_url}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-1 font-semibold text-teal-700 hover:underline"
                              >
                                Open Portal <ExternalLink className="h-3 w-3" />
                              </a>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Uncertainties & Citations */}
                  {turn.agentRun.uncertainties && turn.agentRun.uncertainties.length > 0 && (
                    <div className="rounded-xl border border-slate-200 bg-white p-3 text-xs text-slate-600 space-y-1">
                      <div className="font-semibold text-slate-800 flex items-center gap-1.5">
                        <ShieldAlert className="h-3.5 w-3.5 text-amber-600" />
                        Verification & Uncertainty Notes
                      </div>
                      {turn.agentRun.uncertainties.map((u, idx) => (
                        <div key={idx}>• {u}</div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="flex items-center gap-2 text-sm text-teal-700 font-medium">
              <Loader2 className="h-4 w-4 animate-spin" />
              Running Intent → Discovery (Qdrant) → Eligibility → Documents → Verification → Guidance...
            </div>
          )}
        </CardContent>

        {/* Input Form + Voice Controls */}
        <div className="border-t border-slate-200 p-4 space-y-2 bg-white rounded-b-2xl">
          <form onSubmit={handleSubmit} className="flex flex-wrap gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                listening
                  ? `Listening (${SPEECH_LANG_MAP[language]})... speak now`
                  : t(language, "askPlaceholder")
              }
              className="min-w-[200px] flex-1 rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:border-blue-600 focus:outline-none"
            />
            <button
              type="button"
              onClick={startVoiceCapture}
              disabled={loading || transcribing || (!bhashiniConfigured && !speechApiAvailable)}
              title={
                bhashiniConfigured
                  ? "Record audio for BHASHINI ASR"
                  : speechApiAvailable
                  ? `Speak using browser Web Speech API (${SPEECH_LANG_MAP[language]})`
                  : bhashiniMsg || "Voice recognition unavailable"
              }
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-semibold transition-all ${
                listening
                  ? "border-rose-300 bg-rose-50 text-rose-700 animate-pulse"
                  : bhashiniConfigured || speechApiAvailable
                  ? "border-teal-300 bg-teal-50 text-teal-800 hover:bg-teal-100 cursor-pointer"
                  : "border-slate-200 bg-slate-50 text-slate-400 cursor-not-allowed"
              }`}
            >
              {transcribing ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" /> Transcribing...
                </>
              ) : listening ? (
                <>
                  <Square className="h-3.5 w-3.5" /> Stop Listening
                </>
              ) : bhashiniConfigured || speechApiAvailable ? (
                <>
                  <Mic className="h-4 w-4" />
                  <span>{bhashiniConfigured ? "Voice (BHASHINI)" : "Speak"}</span>
                </>
              ) : (
                <>
                  <MicOff className="h-4 w-4" /> Voice Unavailable
                </>
              )}
            </button>
            <Button type="submit" disabled={loading || !input.trim()}>
              <Send className="h-4 w-4" />
              <span className="hidden sm:inline">{t(language, "send")}</span>
            </Button>
          </form>
          <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
            <span>
              {bhashiniConfigured
                ? "BHASHINI voice ASR active."
                : speechApiAvailable
                ? `Browser Web Speech API active (${SPEECH_LANG_MAP[language]}). Server-side BHASHINI ASR is unconfigured in .env.`
                : bhashiniMsg}
            </span>
            {(bhashiniConfigured || speechApiAvailable) && (
              <div className="flex flex-wrap items-center gap-4">
                <label className="inline-flex items-center gap-1.5 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={autoSendVoice}
                    onChange={(e) => setAutoSendVoice(e.target.checked)}
                    className="rounded border-slate-300 text-teal-600"
                  />
                  Auto-send after speaking
                </label>
                {ttsAvailable && (
                  <label className="inline-flex items-center gap-1.5 cursor-pointer select-none">
                    <input
                      type="checkbox"
                      checked={autoSpeakReply}
                      onChange={(e) => setAutoSpeakReply(e.target.checked)}
                      className="rounded border-slate-300 text-teal-600"
                    />
                    Auto-speak voice reply
                  </label>
                )}
              </div>
            )}
          </div>
        </div>
      </Card>
    </AppShell>
  );
};
