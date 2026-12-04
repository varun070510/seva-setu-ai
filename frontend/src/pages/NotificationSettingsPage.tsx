import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Bell, CheckCircle2, History, Mail, Send } from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, CardHeader, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { tr } from "../i18n/translations";
import {
  NotificationFrequency,
  NotificationLogItem,
  NotificationPreference,
  TestEmailResult,
} from "../types";

export const NotificationSettingsPage: React.FC = () => {
  const { user, language } = useAuth();
  const [prefs, setPrefs] = useState<NotificationPreference | null>(null);
  const [history, setHistory] = useState<NotificationLogItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<TestEmailResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    if (!user) {
      setLoading(false);
      return;
    }
    try {
      const [prefRes, histRes] = await Promise.all([
        api.get<NotificationPreference>("/api/notifications/preferences"),
        api.get<NotificationLogItem[]>("/api/notifications/history"),
      ]);
      setPrefs(prefRes.data);
      setHistory(histRes.data);
    } catch {
      setError(
        tr(
          language,
          "Unable to load notification preferences.",
          "ಅಧಿಸೂಚನೆ ಆದ್ಯತೆಗಳನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
          "सूचना प्राथमिकताएँ लोड नहीं की जा सकीं।"
        )
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prefs) return;
    setSaving(true);
    setStatusMsg(null);
    setError(null);
    try {
      const res = await api.put<NotificationPreference>("/api/notifications/preferences", {
        email_enabled: prefs.email_enabled,
        new_scheme_alerts: prefs.new_scheme_alerts,
        scheme_update_alerts: prefs.scheme_update_alerts,
        deadline_reminders: prefs.deadline_reminders,
        incomplete_application_reminders: prefs.incomplete_application_reminders,
        preferred_frequency: prefs.preferred_frequency,
      });
      setPrefs(res.data);
      setStatusMsg(
        tr(
          language,
          "Notification preferences updated.",
          "ಅಧಿಸೂಚನೆ ಆದ್ಯತೆಗಳನ್ನು ಉಳಿಸಲಾಗಿದೆ.",
          "सूचना प्राथमिकताएँ सहेजी गईं।"
        )
      );
    } catch {
      setError(
        tr(
          language,
          "Failed to update notification preferences.",
          "ಅಧಿಸೂಚನೆ ಆದ್ಯತೆಗಳನ್ನು ಉಳಿಸಲು ವಿಫಲವಾಗಿದೆ.",
          "सूचना प्राथमिकताएँ सहेजने में विफल।"
        )
      );
    } finally {
      setSaving(false);
    }
  };

  const handleSendTestEmail = async () => {
    setTesting(true);
    setError(null);
    setTestResult(null);
    try {
      const res = await api.post<TestEmailResult>("/api/notifications/test-email");
      setTestResult(res.data);
      await loadData();
    } catch {
      setError(
        tr(
          language,
          "Could not trigger test notification email.",
          "ಪರೀಕ್ಷಾ ಇಮೇಲ್ ಕಳುಹಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
          "टेस्ट ईमेल भेजा नहीं जा सका।"
        )
      );
    } finally {
      setTesting(false);
    }
  };

  if (!user) {
    return (
      <AppShell>
        <Card>
          <CardContent className="py-12 text-center space-y-4">
            <Bell className="mx-auto h-10 w-10 text-teal-600" />
            <h2 className="text-xl font-bold text-[#0F2744]">
              {tr(
                language,
                "Sign In to Manage Notification Preferences",
                "ಅಧಿಸೂಚನೆ ಆದ್ಯತೆಗಳನ್ನು ನಿರ್ವಹಿಸಲು ಸೈನ್ ಇನ್ ಮಾಡಿ",
                "सूचना प्राथमिकताएँ प्रबंधित करने के लिए लॉग इन करें"
              )}
            </h2>
            <Link to="/auth">
              <Button>{tr(language, "Sign In / Register", "ಸೈನ್ ಇನ್ / ನೋಂದಣಿ", "लॉग इन / पंजीकरण")}</Button>
            </Link>
          </CardContent>
        </Card>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link to="/dashboard#notifications" className="inline-flex items-center gap-1 text-xs font-semibold text-teal-700 hover:underline mb-1">
            <ArrowLeft className="h-3.5 w-3.5" />
            {tr(language, "Back to Dashboard Notification Center", "ಡ್ಯಾಶ್‌ಬೋರ್ಡ್ ಅಧಿಸೂಚನೆ ಕೇಂದ್ರಕ್ಕೆ ಹಿಂತಿರುಗಿ", "डैशबोर्ड सूचना केंद्र पर लौटें")}
          </Link>
          <h1 className="text-2xl font-bold text-[#0F2744] flex items-center gap-2">
            <Bell className="h-6 w-6 text-teal-600" />
            {tr(language, "Smart Notification & Email Settings", "ಸ್ಮಾರ್ಟ್ ಅಧಿಸೂಚನೆ ಮತ್ತು ಇಮೇಲ್ ಸೆಟ್ಟಿಂಗ್‌ಗಳು", "स्मार्ट सूचना व ईमेल सेटिंग्स")}
          </h1>
          <p className="text-sm text-slate-600">
            {tr(
              language,
              "Control automated alerts for new verified schemes, deadline extensions, and incomplete application reminders.",
              "ಹೊಸ ಪರಿಶೀಲಿಸಿದ ಯೋಜನೆಗಳು, ಗಡುವು ವಿಸ್ತರಣೆಗಳು ಮತ್ತು ಅಪೂರ್ಣ ಅರ್ಜಿ ಜ್ಞಾಪನೆಗಳ ಅಲರ್ಟ್‌ಗಳನ್ನು ನಿಯಂತ್ರಿಸಿ.",
              "नई सत्यापित योजनाओं, अंतिम तिथि विस्तार और अधूरे आवेदन अनुस्मारकों के लिए अलर्ट नियंत्रित करें।"
            )}
          </p>
        </div>
      </div>

      {statusMsg && <Alert variant="success">{statusMsg}</Alert>}
      {error && <Alert variant="danger">{error}</Alert>}
      {prefs && !prefs.email_provider_configured && (
        <Alert variant="warning">
          <div className="font-semibold">
            {tr(
              language,
              "External Outbound Email Not Configured Yet (In-App Mode Active)",
              "ಬಾಹ್ಯ ಇಮೇಲ್ ಪೂರೈಕೆದಾರ ಸೆಟ್ ಆಗಿಲ್ಲ (ಇನ್-ಆ್ಯಪ್ ಮೋಡ್ ಸಕ್ರಿಯ)",
              "बाहरी ईमेल प्रदाता अभी कॉन्फ़िगर नहीं है (इन-ऐप मोड सक्रिय)"
            )}
          </div>
          <div className="text-xs mt-1 space-y-1">
            <p>
              {tr(
                language,
                "SevaSetu AI never fakes email delivery. Add real Gmail SMTP, Brevo, or Resend credentials in the project's .env file and restart the backend server to deliver real inbox emails:",
                "ಸೇವಾ ಸೇತು AI ನಕಲಿ ಇಮೇಲ್ ವಿತರಣೆಯನ್ನು ತೋರಿಸುವುದಿಲ್ಲ. ನಿಜವಾದ ಇಮೇಲ್ ಕಳುಹಿಸಲು .env ಫೈಲ್‌ನಲ್ಲಿ Gmail SMTP, Brevo ಅಥವಾ Resend ವಿವರಗಳನ್ನು ಸೇರಿಸಿ:",
                "सेवा सेतु AI नकली ईमेल डिलीवरी नहीं दिखाता। वास्तविक ईमेल भेजने के लिए .env में Gmail SMTP, Brevo या Resend विवरण जोड़ें:"
              )}
            </p>
            <code className="block rounded-lg bg-amber-100/70 px-2.5 py-1.5 font-mono text-[11px] text-amber-950">
              EMAIL_PROVIDER=gmail • EMAIL_FROM_ADDRESS=your@gmail.com • SMTP_PASSWORD=your_google_app_password
            </code>
          </div>
        </Alert>
      )}
      {testResult && (
        <Alert variant={testResult.delivered ? "success" : "info"}>
          <div className="font-semibold">
            {testResult.delivered
              ? tr(language, "Test Email Delivered to Your Inbox", "ಪರೀಕ್ಷಾ ಇಮೇಲ್ ಕಳುಹಿಸಲಾಗಿದೆ", "टेस्ट ईमेल भेजा गया")
              : tr(language, "Test Email Generated (In-App Preview Ready — External Delivery Unconfigured)", "ಪರೀಕ್ಷಾ ಇಮೇಲ್ ರಚಿಸಲಾಗಿದೆ (ಪೂರ್ವವೀಕ್ಷಣೆ ಸಿದ್ಧ)", "टेस्ट ईमेल तैयार (प्रीव्यू उपलब्ध — बाहरी प्रदाता सेट नहीं)")}
          </div>
          <div className="text-xs mt-1">{testResult.message}</div>
        </Alert>
      )}
      {testResult?.preview_html && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between font-bold text-[#0F2744]">
            <span>
              {tr(language, "Live Test Email Template Preview", "ಪರೀಕ್ಷಾ ಇಮೇಲ್ ಟೆಂಪ್ಲೇಟ್ ಪೂರ್ವವೀಕ್ಷಣೆ", "टेस्ट ईमेल टेम्पलेट प्रीव्यू")}
            </span>
            <Badge variant={testResult.delivered ? "success" : "info"}>
              {testResult.delivered ? "Sent" : "Preview Only (SMTP/API Unset)"}
            </Badge>
          </CardHeader>
          <CardContent>
            <iframe
              title="SevaSetu Test Email Preview"
              srcDoc={testResult.preview_html}
              sandbox=""
              className="h-[460px] w-full rounded-xl border border-slate-200 bg-slate-50"
            />
          </CardContent>
        </Card>
      )}

      {loading || !prefs ? (
        <Card>
          <CardContent className="h-48 animate-pulse bg-slate-100" />
        </Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader className="font-bold text-[#0F2744] flex items-center gap-2">
              <Mail className="h-4 w-4 text-teal-600" />
              {tr(language, "Alert & Reminder Preferences", "ಅಲರ್ಟ್ ಮತ್ತು ಜ್ಞಾಪನೆ ಆದ್ಯತೆಗಳು", "अलर्ट व अनुस्मारक प्राथमिकताएँ")}
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSave} className="space-y-4 text-sm">
                <label className="flex items-start justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3.5 cursor-pointer">
                  <div>
                    <div className="font-bold text-[#0F2744]">
                      {tr(language, "Enable Email Notifications", "ಇಮೇಲ್ ಅಧಿಸೂಚನೆಗಳನ್ನು ಸಕ್ರಿಯಗೊಳಿಸಿ", "ईमेल सूचनाएँ सक्षम करें")}
                    </div>
                    <div className="text-xs text-slate-600">
                      {tr(
                        language,
                        "Master switch for automated citizen alert emails sent to your registered email.",
                        "ನಿಮ್ಮ ನೋಂದಾಯಿತ ಇಮೇಲ್‌ಗೆ ಸ್ವಯಂಚಾಲಿತ ಅಲರ್ಟ್‌ಗಳನ್ನು ಕಳುಹಿಸಲು ಮುಖ್ಯ ಸ್ವಿಚ್.",
                        "आपके पंजीकृत ईमेल पर स्वचालित अलर्ट भेजने का मुख्य नियंत्रण।"
                      )}{" "}
                      ({user.email})
                    </div>
                  </div>
                  <input
                    type="checkbox"
                    checked={prefs.email_enabled}
                    onChange={(e) => setPrefs({ ...prefs, email_enabled: e.target.checked })}
                    className="mt-1 h-4 w-4 accent-teal-600"
                  />
                </label>

                <div className="space-y-2.5 pl-1">
                  {[
                    {
                      key: "new_scheme_alerts" as const,
                      title: tr(language, "New government schemes", "ಹೊಸ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು", "नई सरकारी योजनाएँ"),
                      desc: tr(
                        language,
                        "Alert when newly discovered official schemes match your verified profile.",
                        "ಹೊಸ ಅಧಿಕೃತ ಯೋಜನೆಗಳು ನಿಮ್ಮ ಪ್ರೊಫೈಲ್‌ಗೆ ಹೊಂದಿಕೆಯಾದಾಗ ತಿಳಿಸಿ.",
                        "जब नई आधिकारिक योजनाएँ आपकी प्रोफ़ाइल से मेल खाएँ तब सूचित करें।"
                      ),
                    },
                    {
                      key: "scheme_update_alerts" as const,
                      title: tr(language, "Scheme updates", "ಯೋಜನೆ ನವೀಕರಣಗಳು", "योजना अपडेट"),
                      desc: tr(
                        language,
                        "Alert when verified eligibility criteria, documents, or portal links change.",
                        "ಪರಿಶೀಲಿಸಿದ ಅರ್ಹತೆ, ದಾಖಲೆಗಳು ಅಥವಾ ಪೋರ್ಟಲ್ ಲಿಂಕ್ ಬದಲಾದಾಗ ತಿಳಿಸಿ.",
                        "जब सत्यापित पात्रता, दस्तावेज़ या पोर्टल लिंक बदलें तब सूचित करें।"
                      ),
                    },
                    {
                      key: "deadline_reminders" as const,
                      title: tr(language, "Upcoming deadlines", "ಮುಂಬರುವ ಅಂತಿಮ ದಿನಾಂಕಗಳು", "आगामी अंतिम तिथियाँ"),
                      desc: tr(
                        language,
                        "Alert before verified closing dates and when official deadlines are extended.",
                        "ಪರಿಶೀಲಿಸಿದ ಕೊನೆಯ ದಿನಾಂಕಗಳ ಮೊದಲು ಮತ್ತು ಗಡುವು ವಿಸ್ತರಣೆಯಾದಾಗ ತಿಳಿಸಿ.",
                        "सत्यापित अंतिम तिथि से पहले और तिथि बढ़ने पर सूचित करें।"
                      ),
                    },
                    {
                      key: "incomplete_application_reminders" as const,
                      title: tr(language, "Incomplete applications", "ಅಪೂರ್ಣ ಅರ್ಜಿಗಳು", "अधूरे आवेदन"),
                      desc: tr(
                        language,
                        "Friendly reminders to upload pending documents or complete tracked steps.",
                        "ಬಾಕಿ ದಾಖಲೆಗಳನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಲು ಅಥವಾ ಟ್ರ್ಯಾಕ್ ಮಾಡಿದ ಹಂತಗಳನ್ನು ಪೂರ್ಣಗೊಳಿಸಲು ನೆನಪಿಸಿ.",
                        "लंबित दस्तावेज़ अपलोड करने और अधूरे चरण पूरे करने के लिए अनुस्मारक भेजें।"
                      ),
                    },
                  ].map((opt) => (
                    <label
                      key={opt.key}
                      className="flex items-start justify-between gap-3 rounded-xl border border-slate-200 p-3 cursor-pointer hover:bg-slate-50"
                    >
                      <div>
                        <div className="font-semibold text-[#0F2744]">{opt.title}</div>
                        <div className="text-xs text-slate-500">{opt.desc}</div>
                      </div>
                      <input
                        type="checkbox"
                        checked={prefs[opt.key]}
                        disabled={!prefs.email_enabled}
                        onChange={(e) => setPrefs({ ...prefs, [opt.key]: e.target.checked })}
                        className="mt-1 h-4 w-4 accent-teal-600 disabled:opacity-40"
                      />
                    </label>
                  ))}
                </div>

                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    {tr(language, "Preferred Notification Frequency", "ಆದ್ಯತೆಯ ಅಧಿಸೂಚನೆ ಆವರ್ತನ", "पसंदीदा सूचना आवृत्ति")}
                  </label>
                  <Select
                    value={prefs.preferred_frequency}
                    onChange={(e) =>
                      setPrefs({ ...prefs, preferred_frequency: e.target.value as NotificationFrequency })
                    }
                  >
                    <option value="immediate">{tr(language, "Immediate (Real-Time Verified Alerts)", "ತಕ್ಷಣ (ನೈಜ-ಸಮಯದ ಅಲರ್ಟ್)", "तुरंत (रीयल-टाइम सत्यापित अलर्ट)")}</option>
                    <option value="daily_digest">{tr(language, "Daily Digest", "ದೈನಂದಿನ ಸಾರಾಂಶ", "दैनिक सारांश")}</option>
                    <option value="weekly_digest">{tr(language, "Weekly Digest", "ಸಾಪ್ತಾಹಿಕ ಸಾರಾಂಶ", "साप्ताहिक सारांश")}</option>
                  </Select>
                </div>

                <div className="flex flex-wrap gap-3 pt-2">
                  <Button type="submit" disabled={saving}>
                    <CheckCircle2 className="h-4 w-4" />
                    {saving
                      ? tr(language, "Saving...", "ಉಳಿಸಲಾಗುತ್ತಿದೆ...", "सहेजा जा रहा है...")
                      : tr(language, "Save Preferences", "ಆದ್ಯತೆಗಳನ್ನು ಉಳಿಸಿ", "प्राथमिकताएँ सहेजें")}
                  </Button>
                  <Button type="button" variant="outline" disabled={testing} onClick={handleSendTestEmail}>
                    <Send className="h-4 w-4" />
                    {testing
                      ? tr(language, "Sending Test...", "ಪರೀಕ್ಷಿಸಲಾಗುತ್ತಿದೆ...", "भेजा जा रहा है...")
                      : tr(language, "Send Test Email", "ಪರೀಕ್ಷಾ ಇಮೇಲ್ ಕಳುಹಿಸಿ", "टेस्ट ईमेल भेजें")}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between font-bold text-[#0F2744]">
              <div className="flex items-center gap-2">
                <History className="h-4 w-4 text-teal-600" />
                {tr(language, "Email Delivery History & Audit Log", "ಇಮೇಲ್ ವಿತರಣಾ ಇತಿಹಾಸ", "ईमेल डिलीवरी इतिहास")}
              </div>
              <Badge variant={prefs.email_provider_configured ? "success" : "warning"}>
                {prefs.email_provider_configured
                  ? `${prefs.email_provider}`
                  : tr(language, "Provider Unconfigured", "ಪೂರೈಕೆದಾರ ಸೆಟ್ ಆಗಿಲ್ಲ", "प्रदाता कॉन्फ़िगर नहीं")}
              </Badge>
            </CardHeader>
            <CardContent className="space-y-2.5 text-xs">
              {history.length === 0 ? (
                <p className="text-slate-500 py-6 text-center">
                  {tr(
                    language,
                    "No notification logs yet. Click 'Send Test Email' to verify template rendering and delivery status.",
                    "ಇನ್ನೂ ಯಾವುದೇ ಲಾಗ್‌ಗಳಿಲ್ಲ. ಪರೀಕ್ಷಿಸಲು 'ಪರೀಕ್ಷಾ ಇಮೇಲ್ ಕಳುಹಿಸಿ' ಕ್ಲಿಕ್ ಮಾಡಿ.",
                    "अभी कोई लॉग नहीं है। परीक्षण के लिए 'टेस्ट ईमेल भेजें' पर क्लिक करें।"
                  )}
                </p>
              ) : (
                history.slice(0, 10).map((log) => (
                  <div key={log.id} className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 space-y-1">
                    <div className="flex items-start justify-between gap-2">
                      <span className="font-semibold text-[#0F2744]">{log.subject}</span>
                      <Badge
                        variant={
                          log.delivery_status === "sent"
                            ? "success"
                            : log.delivery_status === "failed"
                              ? "danger"
                              : log.delivery_status === "skipped_unconfigured"
                                ? "info"
                                : "warning"
                        }
                      >
                        {log.delivery_status === "skipped_unconfigured"
                          ? tr(language, "In-App Only (Setup Needed)", "ಇನ್-ಆ್ಯಪ್ ಮಾತ್ರ", "केवल इन-ऐप (सेटअप आवश्यक)")
                          : log.delivery_status}
                      </Badge>
                    </div>
                    <div className="text-slate-600">
                      {tr(language, "Type", "ವಿಧ", "प्रकार")}: {log.notification_type} •{" "}
                      {tr(language, "Provider", "ಪೂರೈಕೆದಾರ", "प्रदाता")}: {log.provider_name || "unconfigured"}
                      {log.retry_count > 0 && ` • retries: ${log.retry_count}/${log.max_retries}`}
                    </div>
                    {log.error_message && <div className="text-[11px] text-amber-800">{log.error_message}</div>}
                    <div className="text-[11px] text-slate-400">{new Date(log.created_at).toLocaleString()}</div>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </AppShell>
  );
};
