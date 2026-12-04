import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bell,
  CalendarClock,
  CheckCheck,
  Clock,
  ExternalLink,
  Mail,
  Settings,
  Sparkles,
  X,
} from "lucide-react";
import { api } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { tr } from "../../i18n/translations";
import { NotificationCenterData } from "../../types";
import { Badge, Button, Card, CardContent, CardHeader } from "../ui/primitives";

function statusVariant(deliveryStatus: string): "success" | "warning" | "danger" | "default" | "teal" | "info" {
  if (deliveryStatus === "sent") return "success";
  if (deliveryStatus === "retrying" || deliveryStatus === "queued") return "warning";
  if (deliveryStatus === "failed" || deliveryStatus === "rate_limited") return "danger";
  return "info";
}

export const NotificationCenter: React.FC = () => {
  const { user, language } = useAuth();
  const [data, setData] = useState<NotificationCenterData | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);

  const loadCenter = async () => {
    if (!user) return;
    try {
      const res = await api.get<NotificationCenterData>("/api/notifications");
      setData(res.data);
    } catch {
      // keep existing UI silent if offline
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCenter();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const handleMarkRead = async (id: string) => {
    setBusyId(id);
    try {
      await api.post(`/api/notifications/${id}/read`);
      await loadCenter();
    } finally {
      setBusyId(null);
    }
  };

  const handleMarkAllRead = async () => {
    await api.post("/api/notifications/read-all");
    await loadCenter();
  };

  const handleDismissReminder = async (id: string) => {
    setBusyId(id);
    try {
      await api.post(`/api/reminders/${id}/dismiss`);
      await loadCenter();
    } finally {
      setBusyId(null);
    }
  };

  if (!user) return null;

  return (
    <Card id="notifications" className="border-teal-200/80 shadow-sm">
      <CardHeader className="flex flex-wrap items-center justify-between gap-3 bg-gradient-to-r from-[#0F2744]/5 to-teal-50/70">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#0F2744] text-teal-300">
            <Bell className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-base font-bold text-[#0F2744] flex items-center gap-2">
              {tr(language, "Smart Notification Center", "ಸ್ಮಾರ್ಟ್ ಅಧಿಸೂಚನೆ ಕೇಂದ್ರ", "स्मार्ट सूचना केंद्र")}
              {data && data.unread_count > 0 && (
                <Badge variant="teal">
                  {data.unread_count} {tr(language, "unread", "ಓದಿಲ್ಲದವು", "अपठित")}
                </Badge>
              )}
            </h2>
            <p className="text-xs text-slate-600">
              {tr(
                language,
                "Verified scheme updates, approaching deadlines, email delivery logs, and application reminders.",
                "ಪರಿಶೀಲಿಸಿದ ಯೋಜನೆ ನವೀಕರಣಗಳು, ಗಡುವುಗಳು, ಇಮೇಲ್ ಸ್ಥಿತಿ ಮತ್ತು ಅರ್ಜಿ ಜ್ಞಾಪನೆಗಳು.",
                "सत्यापित योजना अपडेट, समय-सीमा, ईमेल स्थिति और आवेदन अनुस्मारक।"
              )}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {data && data.unread_count > 0 && (
            <Button variant="outline" size="sm" onClick={handleMarkAllRead}>
              <CheckCheck className="h-3.5 w-3.5" />
              {tr(language, "Mark All Read", "ಎಲ್ಲವನ್ನೂ ಓದಿದಂತೆ ಗುರುತಿಸಿ", "सभी को पठित करें")}
            </Button>
          )}
          <Link to="/notifications/settings">
            <Button variant="outline" size="sm">
              <Settings className="h-3.5 w-3.5" />
              {tr(language, "Notification Settings", "ಅಧಿಸೂಚನೆ ಸೆಟ್ಟಿಂಗ್‌ಗಳು", "सूचना सेटिंग्स")}
            </Button>
          </Link>
        </div>
      </CardHeader>

      <CardContent className="space-y-5 pt-4">
        {loading && !data ? (
          <div className="h-24 animate-pulse rounded-xl bg-slate-100" />
        ) : !data ? (
          <p className="text-xs text-slate-500">
            {tr(language, "Unable to load notification telemetry.", "ಅಧಿಸೂಚನೆ ಮಾಹಿತಿ ಲೋಡ್ ಆಗಲಿಲ್ಲ.", "सूचना विवरण लोड नहीं हो सका।")}
          </p>
        ) : (
          <>
            {/* Preference Status Strip */}
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-xs">
              <div className="flex flex-wrap items-center gap-2">
                <Mail className="h-4 w-4 text-teal-600" />
                <span className="font-semibold text-[#0F2744]">
                  {data.preferences.email_enabled
                    ? tr(language, "Email Alerts Active", "ಇಮೇಲ್ ಅಲರ್ಟ್ ಸಕ್ರಿಯ", "ईमेल अलर्ट सक्रिय")
                    : tr(language, "Email Alerts Paused", "ಇಮೇಲ್ ಅಲರ್ಟ್ ನಿಲ್ಲಿಸಲಾಗಿದೆ", "ईमेल अलर्ट बंद")}
                </span>
                <span className="text-slate-400">•</span>
                <span className="text-slate-600 capitalize">
                  {tr(language, "Frequency", "ಆವರ್ತನ", "आवृत्ति")}: {data.preferences.preferred_frequency.replace("_", " ")}
                </span>
                <span className="text-slate-400">•</span>
                <Badge variant={data.preferences.email_provider_configured ? "success" : "warning"}>
                  {data.preferences.email_provider_configured
                    ? `${tr(language, "Provider", "ಪೂರೈಕೆದಾರ", "प्रदाता")}: ${data.preferences.email_provider}`
                    : tr(language, "In-App Mode (Email Provider Unset)", "ಇನ್-ಆ್ಯಪ್ ಮೋಡ್ (ಇಮೇಲ್ ಪೂರೈಕೆದಾರ ಸೆಟ್ ಆಗಿಲ್ಲ)", "इन-ऐप मोड (ईमेल प्रदाता सेट नहीं)")}
                </Badge>
              </div>
              <Link to="/notifications/settings" className="font-semibold text-teal-700 hover:underline">
                {tr(language, "Configure & Test Email", "ಕಾನ್ಫಿಗರ್ ಮತ್ತು ಪರೀಕ್ಷಾ ಇಮೇಲ್", "सेटिंग व टेस्ट ईमेल")} →
              </Link>
            </div>

            <div className="grid gap-4 lg:grid-cols-2">
              {/* Recent Notifications & Delivery Status */}
              <div className="space-y-2.5">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  {tr(language, "Recent Notifications & Delivery Status", "ಇತ್ತೀಚಿನ ಅಧಿಸೂಚನೆಗಳು ಮತ್ತು ವಿತರಣಾ ಸ್ಥಿತಿ", "हाल की सूचनाएँ और डिलीवरी स्थिति")}
                </h3>
                {data.recent_notifications.length === 0 ? (
                  <p className="rounded-xl border border-dashed border-slate-200 p-4 text-xs text-slate-500">
                    {tr(
                      language,
                      "No notifications recorded yet. Verified scheme updates and reminders will appear here.",
                      "ಇನ್ನೂ ಯಾವುದೇ ಅಧಿಸೂಚನೆಗಳಿಲ್ಲ. ಪರಿಶೀಲಿಸಿದ ಯೋಜನೆ ನವೀಕರಣಗಳು ಇಲ್ಲಿ ಕಾಣಿಸುತ್ತವೆ.",
                      "अभी कोई सूचना नहीं है। सत्यापित योजना अपडेट और अनुस्मारक यहाँ दिखेंगे।"
                    )}
                  </p>
                ) : (
                  <div className="space-y-2">
                    {data.recent_notifications.slice(0, 5).map((item) => (
                      <div
                        key={item.id}
                        className={`rounded-xl border p-3 text-xs transition-colors ${
                          item.is_read ? "border-slate-200 bg-white" : "border-teal-300 bg-teal-50/40"
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="font-semibold text-[#0F2744]">{item.subject}</div>
                          <Badge variant={statusVariant(item.delivery_status)}>{item.delivery_status}</Badge>
                        </div>
                        {item.summary_text && <p className="mt-1 text-slate-600 line-clamp-2">{item.summary_text}</p>}
                        <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                          <span>{new Date(item.created_at).toLocaleString()}</span>
                          <div className="flex items-center gap-2">
                            {item.scheme_id && (
                              <Link to={`/schemes/${item.scheme_id}`} className="font-semibold text-teal-700 hover:underline">
                                {tr(language, "View Scheme", "ಯೋಜನೆ ನೋಡಿ", "योजना देखें")}
                              </Link>
                            )}
                            {!item.is_read && (
                              <button
                                type="button"
                                disabled={busyId === item.id}
                                onClick={() => handleMarkRead(item.id)}
                                className="font-semibold text-blue-700 hover:underline"
                              >
                                {tr(language, "Mark read", "ಓದಿದಂತೆ ಗುರುತಿಸಿ", "पठित करें")}
                              </button>
                            )}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Application Reminders, Verified Updates & Deadlines */}
              <div className="space-y-4">
                <div className="space-y-2">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                    <Clock className="h-3.5 w-3.5 text-amber-600" />
                    {tr(language, "Incomplete Application Reminders", "ಅಪೂರ್ಣ ಅರ್ಜಿ ಜ್ಞಾಪನೆಗಳು", "अधूरे आवेदन अनुस्मारक")}
                  </h3>
                  {data.incomplete_reminders.length === 0 ? (
                    <p className="rounded-xl border border-dashed border-slate-200 p-3 text-xs text-slate-500">
                      {tr(
                        language,
                        "No active application reminders pending.",
                        "ಯಾವುದೇ ಬಾಕಿ ಅರ್ಜಿ ಜ್ಞಾಪನೆಗಳಿಲ್ಲ.",
                        "अभी कोई सक्रिय आवेदन अनुस्मारक नहीं है।"
                      )}
                    </p>
                  ) : (
                    <div className="space-y-2">
                      {data.incomplete_reminders.slice(0, 4).map((rem) => (
                        <div key={rem.id} className="rounded-xl border border-amber-200 bg-amber-50/40 p-3 text-xs">
                          <div className="flex items-start justify-between gap-2">
                            <div>
                              <div className="font-semibold text-[#0F2744]">{rem.scheme_name || rem.scheme_id}</div>
                              <div className="text-slate-600">
                                {rem.reminder_type.replace("_", " ")} • {rem.application_status || tr(language, "Tracked", "ಟ್ರ್ಯಾಕ್", "ट्रैक")}
                              </div>
                            </div>
                            <button
                              type="button"
                              disabled={busyId === rem.id}
                              onClick={() => handleDismissReminder(rem.id)}
                              className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-[11px] font-semibold text-slate-600 hover:bg-white"
                            >
                              <X className="h-3 w-3" /> {tr(language, "Dismiss", "ವಜಾಗೊಳಿಸಿ", "हटाएँ")}
                            </button>
                          </div>
                          <div className="mt-2 flex items-center gap-3 text-[11px]">
                            <Link to="/tracker" className="font-semibold text-teal-700 hover:underline">
                              {tr(language, "Continue Application", "ಅರ್ಜಿ ಮುಂದುವರಿಸಿ", "आवेदन जारी रखें")} →
                            </Link>
                            {rem.application_url && (
                              <a
                                href={rem.application_url}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-1 text-blue-700 hover:underline"
                              >
                                {tr(language, "Official Portal", "ಅಧಿಕೃತ ಪೋರ್ಟಲ್", "आधिकारिक पोर्टल")} <ExternalLink className="h-3 w-3" />
                              </a>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <div className="space-y-2">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center gap-1.5">
                    <Sparkles className="h-3.5 w-3.5 text-teal-600" />
                    {tr(language, "Verified Scheme Alerts & Deadlines", "ಪರಿಶೀಲಿಸಿದ ಯೋಜನೆ ಅಲರ್ಟ್ ಮತ್ತು ಗಡುವುಗಳು", "सत्यापित योजना अलर्ट व अंतिम तिथियाँ")}
                  </h3>
                  {data.new_scheme_alerts.length === 0 && data.upcoming_deadlines.length === 0 ? (
                    <p className="rounded-xl border border-dashed border-slate-200 p-3 text-xs text-slate-500">
                      {tr(
                        language,
                        "No newly published scheme updates or verified fixed closing dates right now.",
                        "ಪ್ರಸ್ತುತ ಯಾವುದೇ ಹೊಸ ಯೋಜನೆ ಅಪ್‌ಡೇಟ್ ಅಥವಾ ದೃಢೀಕೃತ ಅಂತಿಮ ದಿನಾಂಕಗಳಿಲ್ಲ.",
                        "अभी कोई नया सत्यापित योजना अपडेट या निश्चित अंतिम तिथि नहीं है।"
                      )}
                    </p>
                  ) : (
                    <div className="space-y-2">
                      {data.new_scheme_alerts.slice(0, 3).map((upd) => (
                        <div key={upd.id} className="rounded-xl border border-slate-200 bg-slate-50 p-2.5 text-xs">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold text-[#0F2744]">{upd.scheme_name}</span>
                            <Badge variant="success">{upd.verification_status}</Badge>
                          </div>
                          <div className="mt-1 flex items-center justify-between text-[11px] text-slate-600">
                            <span>{upd.update_type.replace("_", " ")}</span>
                            <a href={upd.source_url} target="_blank" rel="noreferrer" className="text-teal-700 hover:underline inline-flex items-center gap-1">
                              {tr(language, "Official Source", "ಅಧಿಕೃತ ಮೂಲ", "आधिकारिक स्रोत")} <ExternalLink className="h-3 w-3" />
                            </a>
                          </div>
                        </div>
                      ))}
                      {data.upcoming_deadlines.slice(0, 3).map((dl) => (
                        <div key={dl.scheme_id} className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-2.5 text-xs flex items-center justify-between gap-2">
                          <div>
                            <div className="font-semibold text-[#0F2744] flex items-center gap-1">
                              <CalendarClock className="h-3.5 w-3.5 text-emerald-700" />
                              <Link to={`/schemes/${dl.scheme_id}`} className="hover:underline">
                                {dl.scheme_name}
                              </Link>
                            </div>
                            <div className="text-[11px] text-emerald-800">
                              {dl.application_close_date ? new Date(dl.application_close_date).toLocaleDateString() : dl.application_deadline} ({dl.deadline_timezone})
                            </div>
                          </div>
                          {dl.deadline_extended && (
                            <Badge variant="teal">{tr(language, "Extended", "ವಿಸ್ತರಿಸಲಾಗಿದೆ", "तिथि बढ़ी")}</Badge>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
};
