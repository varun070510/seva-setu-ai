import React, { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Bot,
  ChevronDown,
  ChevronRight,
  ExternalLink,
  Landmark,
  Loader2,
  Mic,
  MicOff,
  RotateCcw,
  Send,
  ShieldCheck,
  Sparkles,
  User,
  Volume2,
  VolumeX,
} from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Badge, Button, Card, CardContent } from "../components/ui/primitives";
import { FormattedAnswer, stripMarkdownForSpeech } from "../components/ui/FormattedAnswer";
import { useAuth } from "../context/AuthContext";
import { localizeSchemeDisplay } from "../i18n/schemeTranslations";
import { t, tr } from "../i18n/translations";
import { AgentRunResponse, ChatMessage as StoredChatMessage, SupportedLanguage } from "../types";

interface LocalTurn {
  id: string;
  role: "user" | "assistant";
  content: string;
  meta?: Partial<AgentRunResponse> | null;
}

const QUICK_START_SERVICES: Array<{
  title: Record<SupportedLanguage, string>;
  subtitle: Record<SupportedLanguage, string>;
  prompt: Record<SupportedLanguage, string>;
}> = [
  {
    title: { en: "Update Aadhaar", kn: "ಆಧಾರ್ ನವೀಕರಣ", hi: "आधार अपडेट" },
    subtitle: {
      en: "Address, Mobile, Name, DoB & Biometrics",
      kn: "ವಿಳಾಸ, ಮೊಬೈಲ್, ಹೆಸರು, ಜನ್ಮ ದಿನಾಂಕ ಮತ್ತು ಬಯೋಮೆಟ್ರಿಕ್",
      hi: "पता, मोबाइल, नाम, जन्म तिथि व बायोमेट्रिक",
    },
    prompt: {
      en: "What documents are required for Aadhaar updation?",
      kn: "ಆಧಾರ್ ನವೀಕರಣಕ್ಕೆ ಯಾವ ದಾಖಲೆಗಳು ಬೇಕು?",
      hi: "आधार अपडेट के लिए कौन से दस्तावेज़ चाहिए?",
    },
  },
  {
    title: { en: "Karnataka Caste / Income Cert", kn: "ಕರ್ನಾಟಕ ಜಾತಿ / ಆದಾಯ ಪ್ರಮಾಣಪತ್ರ", hi: "कर्नाटक जाति / आय प्रमाण पत्र" },
    subtitle: {
      en: "Nadakacheri, Sakala SLA & ₹40 fee",
      kn: "ನಾಡಕಚೇರಿ, ಸಕಾಲ 21 ದಿನ ಮತ್ತು ₹40 ಶುಲ್ಕ",
      hi: "नादकचेरी, सकाला 21 दिन व ₹40 शुल्क",
    },
    prompt: {
      en: "How do I apply for a caste certificate in Karnataka?",
      kn: "ಕರ್ನಾಟಕದಲ್ಲಿ ಜಾತಿ ಪ್ರಮಾಣಪತ್ರಕ್ಕೆ ಹೇಗೆ ಅರ್ಜಿ ಸಲ್ಲಿಸಬೇಕು?",
      hi: "कर्नाटक में जाति प्रमाण पत्र के लिए आवेदन कैसे करें?",
    },
  },
  {
    title: { en: "Ration Card", kn: "ರೇಷನ್ ಕಾರ್ಡ್", hi: "राशन कार्ड" },
    subtitle: {
      en: "Documents & NFSA / Ahara state portals",
      kn: "ದಾಖಲೆಗಳು ಮತ್ತು NFSA / ಆಹಾರ ಪೋರ್ಟಲ್",
      hi: "दस्तावेज़ व NFSA / राज्य पोर्टल",
    },
    prompt: {
      en: "What are the documents required for a ration card?",
      kn: "ರೇಷನ್ ಕಾರ್ಡ್‌ಗೆ ಯಾವ ದಾಖಲೆಗಳು ಬೇಕು?",
      hi: "राशन कार्ड के लिए कौन से दस्तावेज़ जरूरी हैं?",
    },
  },
  {
    title: { en: "Find Scholarships", kn: "ವಿದ್ಯಾರ್ಥಿವೇತನ ಹುಡುಕಿ", hi: "छात्रवृत्ति खोजें" },
    subtitle: {
      en: "Central NSP & Karnataka Vidyasiri",
      kn: "ಕೇಂದ್ರ NSP ಮತ್ತು ಕರ್ನಾಟಕ ವಿದ್ಯಾಸಿರಿ",
      hi: "केंद्रीय NSP और कर्नाटक विद्यासिरी",
    },
    prompt: {
      en: "I need a scholarship.",
      kn: "ನನಗೆ ವಿದ್ಯಾರ್ಥಿವೇತನ ಬೇಕು.",
      hi: "मुझे छात्रवृत्ति चाहिए।",
    },
  },
  {
    title: { en: "Farmer Support (PM-KISAN)", kn: "ರೈತರ ನೆರವು (PM-KISAN)", hi: "किसान सहायता (PM-KISAN)" },
    subtitle: {
      en: "Check eligibility rules & official links",
      kn: "ಅರ್ಹತೆ ನಿಯಮಗಳು ಮತ್ತು ಅಧಿಕೃತ ಲಿಂಕ್‌ಗಳು",
      hi: "पात्रता नियम व आधिकारिक लिंक",
    },
    prompt: {
      en: "Am I eligible for PM-KISAN?",
      kn: "ನಾನು PM-KISAN ಯೋಜನೆಗೆ ಅರ್ಹನೇ?",
      hi: "क्या मैं PM-KISAN के लिए पात्र हूँ?",
    },
  },
  {
    title: { en: "PAN, Voter ID & Driving Licence", kn: "PAN, ವೋಟರ್ ಐಡಿ ಮತ್ತು ಡ್ರೈವಿಂಗ್ ಲೈಸೆನ್ಸ್", hi: "PAN, वोटर आईडी और ड्राइविंग लाइसेंस" },
    subtitle: {
      en: "Income Tax, ECI & Parivahan portals",
      kn: "ಆದಾಯ ತೆರಿಗೆ, ಚುನಾವಣಾ ಆಯೋಗ ಮತ್ತು ಪರಿವಾಹನ್",
      hi: "आयकर, निर्वाचन आयोग व परिवहन पोर्टल",
    },
    prompt: {
      en: "How do I apply for a driving licence?",
      kn: "ಡ್ರೈವಿಂಗ್ ಲೈಸೆನ್ಸ್‌ಗೆ ಹೇಗೆ ಅರ್ಜಿ ಸಲ್ಲಿಸಬೇಕು?",
      hi: "ड्राइविंग लाइसेंस के लिए आवेदन कैसे करें?",
    },
  },
];

const SPEECH_LOCALE: Record<string, string> = {
  en: "en-IN",
  kn: "kn-IN",
  hi: "hi-IN",
};

const VOICE_SILENCE_DELAY_MS = 3500; // 3.5 seconds after user stops talking before auto-submitting

function splitSpeechChunks(cleanText: string, maxLen = 220): string[] {
  const sentences = cleanText.split(/(?<=[.!?।])\s+/);
  const chunks: string[] = [];
  let current = "";
  for (const s of sentences) {
    const piece = s.trim();
    if (!piece) continue;
    if (current && current.length + piece.length + 1 > maxLen) {
      chunks.push(current);
      current = piece;
    } else {
      current = current ? `${current} ${piece}` : piece;
    }
  }
  if (current) chunks.push(current);
  return chunks.length ? chunks : [cleanText.slice(0, maxLen)];
}

export const AssistantPage: React.FC = () => {
  const { user, language } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const [turns, setTurns] = useState<LocalTurn[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [listening, setListening] = useState(false);
  const [voiceNote, setVoiceNote] = useState<string | null>(null);
  const [voiceCountdownSec, setVoiceCountdownSec] = useState<number | null>(null);
  const [voicePendingQuery, setVoicePendingQuery] = useState<string | null>(null);
  const [voiceLang, setVoiceLang] = useState<SupportedLanguage>(language);
  const [autoSpeakReply, setAutoSpeakReply] = useState(true);
  const [speakingTurnId, setSpeakingTurnId] = useState<string | null>(null);
  const [expandedDetails, setExpandedDetails] = useState<Record<string, boolean>>({});

  const recognitionRef = useRef<any>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const mediaChunksRef = useRef<Blob[]>([]);
  const baseInputBeforeVoiceRef = useRef<string>("");
  const voiceManualStopRef = useRef<boolean>(false);
  const voiceTranscriptRef = useRef<string>("");
  const voiceAutoSubmitTimerRef = useRef<number | null>(null);
  const voiceCountdownIntervalRef = useRef<number | null>(null);
  const activeSpeechTokenRef = useRef<number>(0);
  const sendMessageRef = useRef<(textOverride?: string, forceSpeak?: boolean, langOverride?: SupportedLanguage) => Promise<void>>(
    async () => {}
  );
  const handledQueryParamRef = useRef<string>("");
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setVoiceLang(language);
  }, [language]);

  useEffect(() => {
    if (!user) return;
    api
      .get<StoredChatMessage[]>("/api/chat/history", { params: { session_id: "default" } })
      .then((res) => {
        if (res.data.length > 0) {
          setTurns(
            res.data.map((m) => ({
              id: m.id,
              role: m.role,
              content: m.content,
              meta: m.structured_payload,
            }))
          );
        }
      })
      .catch(() => {});
  }, [user]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns, loading]);

  useEffect(() => {
    const q = searchParams.get("q");
    if (q && q.trim() && handledQueryParamRef.current !== q) {
      handledQueryParamRef.current = q;
      setSearchParams({}, { replace: true });
      sendMessage(q.trim());
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams]);

  const clearVoiceTimers = () => {
    if (voiceAutoSubmitTimerRef.current !== null) {
      window.clearTimeout(voiceAutoSubmitTimerRef.current);
      voiceAutoSubmitTimerRef.current = null;
    }
    if (voiceCountdownIntervalRef.current !== null) {
      window.clearInterval(voiceCountdownIntervalRef.current);
      voiceCountdownIntervalRef.current = null;
    }
    setVoiceCountdownSec(null);
    setVoicePendingQuery(null);
  };

  const stopSpeech = () => {
    activeSpeechTokenRef.current += 1;
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setSpeakingTurnId(null);
  };

  useEffect(() => {
    return () => {
      clearVoiceTimers();
      try {
        recognitionRef.current?.stop();
      } catch {
        // ignore cleanup error
      }
      stopSpeech();
    };
  }, []);

  const speakText = (turnId: string, text: string, langOverride?: SupportedLanguage) => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    if (speakingTurnId === turnId) {
      stopSpeech();
      return;
    }
    stopSpeech();
    const token = activeSpeechTokenRef.current;
    const cleanText = stripMarkdownForSpeech(text).slice(0, 1600);
    if (!cleanText) return;

    const targetLocale = SPEECH_LOCALE[langOverride || language] || "en-IN";
    const voices = window.speechSynthesis.getVoices();
    const matchingVoice =
      voices.find((v) => v.lang.toLowerCase() === targetLocale.toLowerCase()) ||
      voices.find((v) => v.lang.toLowerCase().startsWith((langOverride || language).toLowerCase()));

    const chunks = splitSpeechChunks(cleanText, 220);
    setSpeakingTurnId(turnId);

    const speakChunkAt = (index: number) => {
      if (activeSpeechTokenRef.current !== token || index >= chunks.length) {
        if (activeSpeechTokenRef.current === token) setSpeakingTurnId(null);
        return;
      }
      const utterance = new SpeechSynthesisUtterance(chunks[index]);
      utterance.lang = targetLocale;
      if (matchingVoice) utterance.voice = matchingVoice;
      utterance.rate = 1.0;
      utterance.onend = () => speakChunkAt(index + 1);
      utterance.onerror = () => {
        if (activeSpeechTokenRef.current === token) setSpeakingTurnId(null);
      };
      window.speechSynthesis.speak(utterance);
    };

    speakChunkAt(0);
  };

  const sendMessage = async (
    textOverride?: string,
    forceSpeakReply = false,
    langOverride?: SupportedLanguage
  ) => {
    const query = (textOverride ?? input).trim();
    if (!query || loading) return;

    clearVoiceTimers();
    voiceTranscriptRef.current = "";
    const effectiveLang = langOverride || language;
    const shouldSpeak = forceSpeakReply || autoSpeakReply;

    const historySnapshot = turns.slice(-8).map((turn) => ({
      role: turn.role,
      content: turn.content,
      structured_payload: turn.meta || {},
    }));

    setError(null);
    setInput("");
    const userTurn: LocalTurn = { id: `u-${Date.now()}`, role: "user", content: query };
    setTurns((prev) => [...prev, userTurn]);
    setLoading(true);

    try {
      if (user) {
        const res = await api.post<{ message: StoredChatMessage; agent_run: AgentRunResponse }>("/api/chat", {
          message: query,
          language: effectiveLang,
          session_id: "default",
        });
        const run = res.data.agent_run;
        const assistantId = res.data.message.id;
        setTurns((prev) => [
          ...prev,
          {
            id: assistantId,
            role: "assistant",
            content: run.roadmap_summary,
            meta: run,
          },
        ]);
        if (shouldSpeak) speakText(assistantId, run.roadmap_summary, effectiveLang);
      } else {
        const res = await api.post<AgentRunResponse>("/api/agents/run", {
          message: query,
          language: effectiveLang,
          save_recommendations: false,
          conversation_history: historySnapshot,
        });
        const run = res.data;
        const assistantId = `a-${Date.now()}`;
        setTurns((prev) => [
          ...prev,
          {
            id: assistantId,
            role: "assistant",
            content: run.roadmap_summary,
            meta: run,
          },
        ]);
        if (shouldSpeak) speakText(assistantId, run.roadmap_summary, effectiveLang);
      }
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          tr(
            language,
            "Unable to get a response right now. Please try again.",
            "ಪ್ರಸ್ತುತ ಉತ್ತರ ಪಡೆಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
            "अभी उत्तर प्राप्त नहीं हो सका। कृपया पुनः प्रयास करें।"
          )
      );
    } finally {
      setLoading(false);
    }
  };

  sendMessageRef.current = sendMessage;

  const scheduleVoiceAutoSubmit = (spokenQuery: string, speechLanguage: SupportedLanguage) => {
    const trimmed = spokenQuery.trim();
    if (!trimmed) return;
    clearVoiceTimers();
    setVoicePendingQuery(trimmed);

    const deadlineMs = Date.now() + VOICE_SILENCE_DELAY_MS;
    setVoiceCountdownSec(Math.ceil(VOICE_SILENCE_DELAY_MS / 1000));

    voiceCountdownIntervalRef.current = window.setInterval(() => {
      const remaining = Math.max(0, Math.ceil((deadlineMs - Date.now()) / 1000));
      setVoiceCountdownSec(remaining);
    }, 500);

    voiceAutoSubmitTimerRef.current = window.setTimeout(() => {
      clearVoiceTimers();
      voiceManualStopRef.current = true;
      try {
        recognitionRef.current?.stop();
      } catch {
        // ignore if already stopped
      }
      setListening(false);
      setVoiceNote(
        `${tr(language, "Voice query sent", "ಧ್ವನಿ ಪ್ರಶ್ನೆ ಕಳುಹಿಸಲಾಗಿದೆ", "वॉइस प्रश्न भेजा गया")}: "${trimmed}"`
      );
      sendMessageRef.current(trimmed, true, speechLanguage);
    }, VOICE_SILENCE_DELAY_MS);
  };

  const toggleVoiceInput = async () => {
    setVoiceNote(null);
    stopSpeech();
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (SpeechRecognition) {
      if (listening && recognitionRef.current) {
        voiceManualStopRef.current = true;
        recognitionRef.current.stop();
        setListening(false);
        const captured = voiceTranscriptRef.current.trim();
        if (captured) {
          scheduleVoiceAutoSubmit(captured, voiceLang);
        }
        return;
      }
      clearVoiceTimers();
      voiceManualStopRef.current = false;
      voiceTranscriptRef.current = "";
      baseInputBeforeVoiceRef.current = input.trim();

      const activeSpeechLang = voiceLang;
      const recognition = new SpeechRecognition();
      recognition.lang = SPEECH_LOCALE[activeSpeechLang] || "en-IN";
      recognition.interimResults = true;
      recognition.continuous = true;
      recognition.maxAlternatives = 1;
      recognition.onstart = () => {
        setListening(true);
        setVoiceNote(
          tr(
            language,
            `Listening in ${recognition.lang}... Pause 3–4 seconds after finishing to send & hear reply.`,
            `${recognition.lang} ನಲ್ಲಿ ಆಲಿಸಲಾಗುತ್ತಿದೆ... ಮಾತನಾಡಿದ ನಂತರ 3–4 ಸೆಕೆಂಡ್ ವಿರಾಮ ನೀಡಿ, ಸ್ವಯಂಚಾಲಿತವಾಗಿ ಕಳುಹಿಸಿ ಧ್ವನಿ ಉತ್ತರ ನೀಡಲಾಗುತ್ತದೆ.`,
            `${recognition.lang} में सुना जा रहा है... बोलने के बाद 3–4 सेकंड रुकें, प्रश्न स्वतः भेजकर टेक्स्ट और आवाज़ दोनों में उत्तर दिया जाएगा।`
          )
        );
      };
      recognition.onerror = (event: any) => {
        if (event.error === "no-speech" && voiceTranscriptRef.current.trim()) {
          return;
        }
        setListening(false);
        setVoiceNote(
          tr(
            language,
            `Voice microphone unavailable (${event.error}). You can type your question below.`,
            `ಧ್ವನಿ ಮೈಕ್ರೊಫೋನ್ ಲಭ್ಯವಿಲ್ಲ (${event.error}). ದಯವಿಟ್ಟು ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ.`,
            `वॉइस माइक्रोफ़ोन उपलब्ध नहीं है (${event.error})। कृपया नीचे टाइप करें।`
          )
        );
      };
      recognition.onend = () => {
        setListening(false);
        const captured = voiceTranscriptRef.current.trim();
        if (captured && voiceAutoSubmitTimerRef.current === null && !voiceManualStopRef.current) {
          scheduleVoiceAutoSubmit(captured, activeSpeechLang);
        }
      };
      recognition.onresult = (event: any) => {
        let spoken = "";
        for (let i = 0; i < event.results.length; i += 1) {
          spoken += (event.results[i]?.[0]?.transcript || "") + " ";
        }
        const cleaned = spoken.replace(/\s+/g, " ").trim();
        if (cleaned) {
          const combined = baseInputBeforeVoiceRef.current
            ? `${baseInputBeforeVoiceRef.current} ${cleaned}`
            : cleaned;
          voiceTranscriptRef.current = combined;
          setInput(combined);
          // Reset 3.5s silence timer whenever user continues speaking; send after 3.5s pause
          scheduleVoiceAutoSubmit(combined, activeSpeechLang);
        }
      };
      recognitionRef.current = recognition;
      recognition.start();
      return;
    }

    if (navigator.mediaDevices?.getUserMedia) {
      if (listening && mediaRecorderRef.current) {
        mediaRecorderRef.current.stop();
        setListening(false);
        return;
      }
      clearVoiceTimers();
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        const recorder = new MediaRecorder(stream);
        mediaChunksRef.current = [];
        recorder.ondataavailable = (ev) => {
          if (ev.data.size > 0) mediaChunksRef.current.push(ev.data);
        };
        recorder.onstop = async () => {
          stream.getTracks().forEach((track) => track.stop());
          const blob = new Blob(mediaChunksRef.current, { type: "audio/webm" });
          const fd = new FormData();
          fd.append("audio", blob, "citizen_voice.webm");
          fd.append("language", voiceLang);
          try {
            const resp = await api.post<{ transcript: string }>("/api/voice/transcribe", fd);
            if (resp.data.transcript) {
              const combined = baseInputBeforeVoiceRef.current
                ? `${baseInputBeforeVoiceRef.current} ${resp.data.transcript}`
                : resp.data.transcript;
              setInput(combined);
              scheduleVoiceAutoSubmit(combined, voiceLang);
            }
          } catch (err: any) {
            setVoiceNote(
              err?.response?.data?.detail ||
                tr(
                  language,
                  "Server voice transcription is not configured.",
                  "ಸರ್ವರ್ ಧ್ವನಿ ಪ್ರತಿಲೇಖನ ಕಾನ್ಫಿಗರ್ ಆಗಿಲ್ಲ.",
                  "सर्वर वॉइस ट्रांसक्रिप्शन कॉन्फ़िगर नहीं है।"
                )
            );
          }
        };
        mediaRecorderRef.current = recorder;
        recorder.start();
        setListening(true);
        setVoiceNote(
          tr(
            language,
            "Recording... Click Mic again when finished speaking (will wait 3–4s and reply in text & voice).",
            "ರೆಕಾರ್ಡ್ ಆಗುತ್ತಿದೆ... ಮಾತನಾಡಿದ ನಂತರ ಮೈಕ್ ಕ್ಲಿಕ್ ಮಾಡಿ.",
            "रिकॉर्डिंग चालू है... बोलने के बाद फिर से माइक दबाएं।"
          )
        );
        return;
      } catch {
        setVoiceNote(tr(language, "Microphone permission denied.", "ಮೈಕ್ರೊಫೋನ್ ಅನುಮತಿ ನಿರಾಕರಿಸಲಾಗಿದೆ.", "माइक्रोफ़ोन अनुमति अस्वीकृत।"));
        return;
      }
    }

    setVoiceNote(
      tr(
        language,
        "Voice input works in Chrome/Edge or when BHASHINI ASR credentials are set.",
        "ಧ್ವನಿ ಇನ್‌ಪುಟ್ Chrome/Edge ನಲ್ಲಿ ಅಥವಾ BHASHINI ASR ಸೆಟ್ಟಿಂಗ್‌ನೊಂದಿಗೆ ಕಾರ್ಯನಿರ್ವಹಿಸುತ್ತದೆ.",
        "वॉइस इनपुट Chrome/Edge में या BHASHINI ASR के साथ काम करता है।"
      )
    );
  };

  const handleNewChat = () => {
    clearVoiceTimers();
    stopSpeech();
    setTurns([]);
    setError(null);
    setVoiceNote(null);
  };

  return (
    <AppShell>
      <div className="mx-auto max-w-4xl space-y-4">
        {/* Clean Citizen Header */}
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-5 py-4 shadow-sm">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-600 text-white">
              <Bot className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-lg font-extrabold text-[#0F2744]">
                {t(language, "navAssistant")}
              </h1>
              <p className="text-xs text-slate-500">
                {tr(
                  language,
                  "Ask about Aadhaar updates, certificates, Ration Card, PAN, Voter ID, or welfare schemes (mixed English words supported).",
                  "ಆಧಾರ್ ನವೀಕರಣ, ಪ್ರಮಾಣಪತ್ರ, ರೇಷನ್ ಕಾರ್ಡ್, PAN, ವೋಟರ್ ಐಡಿ ಅಥವಾ ಯೋಜನೆಗಳ ಬಗ್ಗೆ ಕೇಳಿ (ಕನ್ನಡ+ಇಂಗ್ಲಿಷ್ ಮಿಶ್ರ ಮಾತು ಅರ್ಥವಾಗುತ್ತದೆ).",
                  "आधार अपडेट, प्रमाण पत्र, राशन कार्ड, PAN, वोटर आईडी या योजनाओं के बारे में पूछें (हिन्दी+अंग्रेज़ी मिश्रित भाषा समर्थित)।"
                )}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {/* Voice Mic Speech Locale selector */}
            <div className="flex items-center gap-1 rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs">
              <Mic className="h-3.5 w-3.5 text-teal-600" />
              <select
                aria-label="Voice Speech Language"
                value={voiceLang}
                onChange={(e) => setVoiceLang(e.target.value as SupportedLanguage)}
                className="bg-transparent font-medium text-slate-700 focus:outline-none"
              >
                <option value="en">{tr(language, "Mic: English/Mix", "ಮೈಕ್: ಇಂಗ್ಲಿಷ್", "माइक: अंग्रेज़ी")}</option>
                <option value="kn">{tr(language, "Mic: Kannada+Eng", "ಮೈಕ್: ಕನ್ನಡ+ಇಂಗ್ಲಿಷ್", "माइक: कन्नड़+अंग्रेज़ी")}</option>
                <option value="hi">{tr(language, "Mic: Hindi+Eng", "ಮೈಕ್: ಹಿಂದಿ+ಇಂಗ್ಲಿಷ್", "माइक: हिन्दी+अंग्रेज़ी")}</option>
              </select>
            </div>

            <button
              type="button"
              onClick={() => {
                if (autoSpeakReply) stopSpeech();
                setAutoSpeakReply((prev) => !prev);
              }}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
                autoSpeakReply
                  ? "border-teal-300 bg-teal-50 text-teal-800"
                  : "border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100"
              }`}
            >
              {autoSpeakReply ? <Volume2 className="h-3.5 w-3.5" /> : <VolumeX className="h-3.5 w-3.5" />}
              {autoSpeakReply
                ? tr(language, "Voice Reply ON", "ಧ್ವನಿ ಉತ್ತರ ಚಾಲನೆ", "वॉइस उत्तर चालू")
                : tr(language, "Read Aloud", "ಗಟ್ಟಿಯಾಗಿ ಓದಿ", "सुनें")}
            </button>
            {turns.length > 0 && (
              <Button variant="outline" size="sm" onClick={handleNewChat}>
                <RotateCcw className="h-3.5 w-3.5" />
                {tr(language, "New Chat", "ಹೊಸ ಚಾಟ್", "नई चैट")}
              </Button>
            )}
          </div>
        </div>

        {/* Chat Area */}
        <Card className="border-slate-200 shadow-sm">
          <CardContent className="space-y-4 p-4 sm:p-6">
            {turns.length === 0 ? (
              <div className="py-6 text-center">
                <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-teal-50 text-teal-700">
                  <Sparkles className="h-6 w-6" />
                </div>
                <h2 className="text-lg font-bold text-[#0F2744]">
                  {tr(
                    language,
                    "How can SevaSetu help you today?",
                    "ಇಂದು ಸೇವಾ ಸೇತು ನಿಮಗೆ ಹೇಗೆ ಸಹಾಯ ಮಾಡಬಹುದು?",
                    "आज सेवा सेतु आपकी किस प्रकार सहायता कर सकता है?"
                  )}
                </h2>
                <p className="mx-auto mt-1 max-w-lg text-xs text-slate-500">
                  {tr(
                    language,
                    "Pick a common topic below or type/speak in English, Kannada, Hindi, or mixed language.",
                    "ಕೆಳಗಿನ ವಿಷಯವನ್ನು ಆಯ್ಕೆಮಾಡಿ ಅಥವಾ ಕನ್ನಡ, ಹಿಂದಿ, ಇಂಗ್ಲಿಷ್ ಅಥವಾ ಮಿಶ್ರ ಭಾಷೆಯಲ್ಲಿ ಕೇಳಿ.",
                    "नीचे से विषय चुनें या हिन्दी, कन्नड़, अंग्रेज़ी या मिश्रित भाषा में पूछें।"
                  )}
                </p>

                <div className="mt-5 grid gap-2.5 text-left sm:grid-cols-2 lg:grid-cols-3">
                  {QUICK_START_SERVICES.map((item) => (
                    <button
                      key={item.title.en}
                      type="button"
                      onClick={() => sendMessage(item.prompt[language])}
                      className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-left transition hover:border-teal-400 hover:bg-teal-50/40"
                    >
                      <p className="text-xs font-bold text-[#0F2744]">{item.title[language]}</p>
                      <p className="mt-0.5 text-[11px] text-slate-500">{item.subtitle[language]}</p>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="space-y-4 max-h-[60vh] overflow-y-auto pr-1">
                {turns.map((turn) => {
                  const meta = turn.meta;
                  const quickReplies = meta?.quick_replies || [];
                  const detailsOpen = !!expandedDetails[turn.id];
                  const sourcesCount =
                    (meta?.citations?.length || 0) +
                    (meta?.connected_portals?.length || 0) +
                    (meta?.service_guides?.length || 0);

                  return (
                    <div
                      key={turn.id}
                      className={`flex gap-3 ${turn.role === "user" ? "justify-end" : "justify-start"}`}
                    >
                      {turn.role === "assistant" && (
                        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-teal-600 text-white mt-0.5">
                          <Bot className="h-4 w-4" />
                        </div>
                      )}

                      <div
                        className={`max-w-[88%] rounded-2xl px-4 py-3 text-sm ${
                          turn.role === "user"
                            ? "bg-[#0F2744] text-white"
                            : "bg-slate-50 border border-slate-200 text-slate-800"
                        }`}
                      >
                        {turn.role === "user" ? (
                          <div className="whitespace-pre-wrap leading-relaxed">{turn.content}</div>
                        ) : (
                          <>
                            <FormattedAnswer content={turn.content} />

                            {/* Interactive Quick Reply Chips for Clarifications */}
                            {quickReplies.length > 0 && (
                              <div className="mt-3 flex flex-wrap gap-1.5 border-t border-slate-200/80 pt-2.5">
                                {quickReplies.map((qr) => (
                                  <button
                                    key={qr}
                                    type="button"
                                    disabled={loading}
                                    onClick={() => sendMessage(qr)}
                                    className="rounded-full border border-teal-300 bg-white px-3 py-1 text-xs font-semibold text-teal-800 shadow-xs transition hover:bg-teal-600 hover:text-white disabled:opacity-50"
                                  >
                                    {qr}
                                  </button>
                                ))}
                              </div>
                            )}

                            {/* Scheme Cards when welfare schemes matched */}
                            {meta?.recommendations && meta.recommendations.length > 0 && (
                              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                                {meta.recommendations.map((rec) => {
                                  const loc = localizeSchemeDisplay(
                                    rec.scheme_id,
                                    language,
                                    rec.scheme_name,
                                    rec.benefits
                                  );
                                  return (
                                    <div
                                      key={rec.scheme_id}
                                      className="rounded-xl border border-slate-200 bg-white p-3"
                                    >
                                      <div className="flex items-start justify-between gap-2">
                                        <Link
                                          to={`/schemes/${rec.scheme_id}`}
                                          className="text-xs font-bold text-[#0F2744] hover:text-teal-700"
                                        >
                                          {loc.name}
                                        </Link>
                                        <Badge
                                          variant={
                                            rec.eligibility_status === "PASS" ? "success" : "warning"
                                          }
                                        >
                                          {rec.eligibility_status === "PASS"
                                            ? tr(language, "Likely Eligible", "ಅರ್ಹರಾಗಬಹುದು", "संभावित पात्र")
                                            : tr(language, "Check Details", "ವಿವರ ಪರಿಶೀಲಿಸಿ", "विवरण जांचें")}
                                        </Badge>
                                      </div>
                                      <p className="mt-1 text-[11px] text-slate-600 line-clamp-2">
                                        {loc.benefits}
                                      </p>
                                      <a
                                        href={rec.application_url}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        className="mt-2 inline-flex items-center gap-1 text-[11px] font-semibold text-teal-700 hover:underline"
                                      >
                                        {tr(language, "Apply on Official Portal", "ಅಧಿಕೃತ ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ಅರ್ಜಿ ಸಲ್ಲಿಸಿ", "आधिकारिक पोर्टल पर आवेदन करें")}
                                        <ExternalLink className="h-3 w-3" />
                                      </a>
                                    </div>
                                  );
                                })}
                              </div>
                            )}

                            {/* Action bar */}
                            <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/80 pt-2">
                              <button
                                type="button"
                                onClick={() =>
                                  speakText(
                                    turn.id,
                                    turn.content,
                                    (meta?.language as SupportedLanguage) || language
                                  )
                                }
                                className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold transition ${
                                  speakingTurnId === turn.id
                                    ? "bg-teal-600 text-white"
                                    : "bg-white border border-slate-200 text-slate-600 hover:bg-slate-100"
                                }`}
                              >
                                <Volume2 className="h-3 w-3" />
                                {speakingTurnId === turn.id
                                  ? tr(language, "Stop Reading", "ಓದುವುದನ್ನು ನಿಲ್ಲಿಸಿ", "पढ़ना रोकें")
                                  : tr(language, "Read Aloud", "ಗಟ್ಟಿಯಾಗಿ ಓದಿ", "सुनें")}
                              </button>

                              {meta && (
                                <button
                                  type="button"
                                  onClick={() =>
                                    setExpandedDetails((prev) => ({
                                      ...prev,
                                      [turn.id]: !prev[turn.id],
                                    }))
                                  }
                                  className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-500 hover:text-[#0F2744]"
                                >
                                  {detailsOpen ? (
                                    <ChevronDown className="h-3.5 w-3.5" />
                                  ) : (
                                    <ChevronRight className="h-3.5 w-3.5" />
                                  )}
                                  {tr(language, "Sources & Verification", "ಮೂಲಗಳು ಮತ್ತು ಪರಿಶೀಲನೆ", "स्रोत और सत्यापन")} ({sourcesCount})
                                </button>
                              )}
                            </div>

                            {detailsOpen && meta && (
                              <div className="mt-2 rounded-xl border border-slate-200 bg-white p-3 text-[11px] text-slate-600 space-y-2">
                                <div className="flex flex-wrap gap-1.5">
                                  <Badge variant="info">{meta.intent}</Badge>
                                  <Badge variant="default">{meta.llm_provider_used}</Badge>
                                  <Badge variant="default">{meta.total_execution_time_ms} ms</Badge>
                                  {meta.run_id && (
                                    <Link
                                      to={`/inspector?run=${meta.run_id}`}
                                      className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 font-semibold text-[#0F2744] hover:bg-slate-200"
                                    >
                                      {tr(language, "Inspect Trace", "ಏಜೆಂಟ್ ವಿವರ ನೋಡಿ", "ट्रेस देखें")}
                                    </Link>
                                  )}
                                </div>

                                {meta.connected_portals && meta.connected_portals.length > 0 && (
                                  <div className="space-y-1">
                                    <div className="flex items-center gap-1 font-semibold text-slate-700">
                                      <Landmark className="h-3 w-3 text-teal-700" />
                                      {tr(language, "Verified Official Portals", "ಪರಿಶೀಲಿಸಿದ ಅಧಿಕೃತ ಪೋರ್ಟಲ್‌ಗಳು", "सत्यापित आधिकारिक पोर्टल")}
                                    </div>
                                    <div className="flex flex-wrap gap-1.5">
                                      {meta.connected_portals.map((portal) => (
                                        <a
                                          key={portal.id}
                                          href={portal.official_url}
                                          target="_blank"
                                          rel="noopener noreferrer"
                                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2 py-1 text-teal-700 hover:bg-teal-50"
                                        >
                                          {portal.name}
                                          <ExternalLink className="h-2.5 w-2.5" />
                                        </a>
                                      ))}
                                    </div>
                                  </div>
                                )}
                              </div>
                            )}
                          </>
                        )}
                      </div>

                      {turn.role === "user" && (
                        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-[#0F2744] text-white mt-0.5">
                          <User className="h-4 w-4" />
                        </div>
                      )}
                    </div>
                  );
                })}

                {loading && (
                  <div className="flex items-center gap-2.5 text-xs font-medium text-teal-700">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    {tr(
                      language,
                      "Checking verified Indian government portals and rules...",
                      "ಪರಿಶೀಲಿಸಿದ ಭಾರತೀಯ ಸರ್ಕಾರಿ ಪೋರ್ಟಲ್ ಮತ್ತು ನಿಯಮಗಳನ್ನು ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ...",
                      "सत्यापित भारतीय सरकारी पोर्टलों और नियमों की जांच की जा रही है..."
                    )}
                  </div>
                )}
                <div ref={bottomRef} />
              </div>
            )}

            {error && (
              <div className="rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-700">
                {error}
              </div>
            )}

            {voicePendingQuery && voiceCountdownSec !== null && (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-teal-200 bg-teal-50 px-3.5 py-2 text-xs text-teal-900">
                <div>
                  <span className="font-semibold">
                    {tr(
                      language,
                      `Captured voice: "${voicePendingQuery}" — sending & speaking reply in ${voiceCountdownSec}s...`,
                      `ಧ್ವನಿ ಗುರುತಿಸಲಾಗಿದೆ: "${voicePendingQuery}" — ${voiceCountdownSec} ಸೆಕೆಂಡ್‌ಗಳಲ್ಲಿ ಕಳುಹಿಸಿ ಉತ್ತರ ಓದಲಾಗುತ್ತದೆ...`,
                      `आवाज़ प्राप्त: "${voicePendingQuery}" — ${voiceCountdownSec} सेकंड में भेजकर टेक्स्ट व आवाज़ में उत्तर दिया जाएगा...`
                    )}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      const q = voicePendingQuery;
                      clearVoiceTimers();
                      voiceManualStopRef.current = true;
                      try {
                        recognitionRef.current?.stop();
                      } catch {
                        // ignore
                      }
                      setListening(false);
                      sendMessage(q, true, voiceLang);
                    }}
                    className="rounded-lg bg-teal-700 px-2.5 py-1 font-semibold text-white hover:bg-teal-800"
                  >
                    {tr(language, "Send Now", "ಈಗ ಕಳುಹಿಸಿ", "अभी भेजें")}
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      clearVoiceTimers();
                      voiceManualStopRef.current = true;
                      try {
                        recognitionRef.current?.stop();
                      } catch {
                        // ignore
                      }
                      setListening(false);
                    }}
                    className="rounded-lg border border-teal-300 bg-white px-2.5 py-1 font-semibold text-teal-800 hover:bg-teal-100"
                  >
                    {tr(language, "Cancel", "ರದ್ದುಮಾಡಿ", "रद्द करें")}
                  </button>
                </div>
              </div>
            )}

            {voiceNote && (
              <div className="rounded-xl bg-blue-50 px-3 py-2 text-xs text-blue-800">
                {voiceNote}
              </div>
            )}

            {/* Simple Chat Input Bar */}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                sendMessage();
              }}
              className="flex flex-col gap-2 border-t border-slate-200 pt-3 sm:flex-row"
            >
              <div className="relative flex-1">
                <input
                  type="text"
                  value={input}
                  onChange={(e) => {
                    if (voiceAutoSubmitTimerRef.current !== null) {
                      clearVoiceTimers();
                    }
                    setInput(e.target.value);
                  }}
                  placeholder={t(language, "askPlaceholder")}
                  aria-label="Ask Indian government service question"
                  className="w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 pr-11 text-sm text-slate-900 focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                />
                <button
                  type="button"
                  onClick={toggleVoiceInput}
                  title={tr(language, "Speak your question", "ಮಾತನಾಡಿ ಕೇಳಿ", "बोलकर पूछें")}
                  className={`absolute right-2 top-1/2 -translate-y-1/2 rounded-lg p-1.5 transition ${
                    listening
                      ? "bg-rose-100 text-rose-700 animate-pulse"
                      : "text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                  }`}
                >
                  {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                </button>
              </div>
              <Button type="submit" disabled={loading || !input.trim()} className="shrink-0">
                <Send className="h-4 w-4" />
                {t(language, "send")}
              </Button>
            </form>

            <div className="flex items-center justify-center gap-1.5 text-[11px] text-slate-400">
              <ShieldCheck className="h-3.5 w-3.5 text-teal-600" />
              {tr(
                language,
                "Guidance is sourced from verified .gov.in / .nic.in portals. Never share OTPs or PINs.",
                "ಮಾಹಿತಿಯನ್ನು ಅಧಿಕೃತ .gov.in / .nic.in ಪೋರ್ಟಲ್‌ಗಳಿಂದ ಪಡೆಯಲಾಗಿದೆ. OTP ಅಥವಾ PIN ಹಂಚಿಕೊಳ್ಳಬೇಡಿ.",
                "मार्गदर्शन सत्यापित .gov.in / .nic.in पोर्टलों से प्राप्त है। कभी भी OTP या PIN साझा न करें।"
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </AppShell>
  );
};
