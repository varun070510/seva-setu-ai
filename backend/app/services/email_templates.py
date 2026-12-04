from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


BRAND_NAME = "SEVASETU AI"
BRAND_TAGLINE = "One Citizen. Every Service. One Intelligent Platform."

_TEMPLATE_META: Dict[str, Dict[str, str]] = {
    "new_scheme": {
        "badge": "NEW VERIFIED SCHEME ALERT",
        "accent": "#0D9488",
        "accent_bg": "#CCFBF1",
        "accent_text": "#0F766E",
        "headline": "A New Government Scheme Matching Your Profile Is Available",
    },
    "scheme_update": {
        "badge": "VERIFIED SCHEME UPDATE",
        "accent": "#1D4ED8",
        "accent_bg": "#DBEAFE",
        "accent_text": "#1E40AF",
        "headline": "Important Verified Update to a Tracked Government Scheme",
    },
    "upcoming_deadline": {
        "badge": "UPCOMING APPLICATION DEADLINE",
        "accent": "#D97706",
        "accent_bg": "#FEF3C7",
        "accent_text": "#B45309",
        "headline": "Verified Application Deadline Is Approaching Soon",
    },
    "incomplete_application": {
        "badge": "APPLICATION PROGRESS REMINDER",
        "accent": "#0F2744",
        "accent_bg": "#E2E8F0",
        "accent_text": "#0F2744",
        "headline": "Continue Your Saved Government Scheme Application",
    },
    "deadline_extension": {
        "badge": "DEADLINE EXTENSION NOTICE",
        "accent": "#059669",
        "accent_bg": "#D1FAE5",
        "accent_text": "#065F46",
        "headline": "Verified Application Closing Date Has Been Updated",
    },
    "test_email": {
        "badge": "TEST NOTIFICATION (VERIFICATION CHECK)",
        "accent": "#0D9488",
        "accent_bg": "#CCFBF1",
        "accent_text": "#0F766E",
        "headline": "SevaSetu AI Email Delivery Configuration Check",
    },
}


@dataclass
class RenderedEmailContent:
    subject: str
    html_body: str
    text_body: str
    summary_text: str


def _safe_url(raw_url: Optional[str], fallback: str) -> str:
    candidate = (raw_url or "").strip()
    if candidate.startswith("https://") or candidate.startswith("http://"):
        return candidate
    return fallback


def _esc(val: Optional[Any]) -> str:
    return html.escape("" if val is None else str(val), quote=True)


def render_notification_email(
    *,
    notification_type: str,
    subject: str,
    recipient_name: str,
    scheme_name: str,
    short_description: str,
    department: str,
    who_can_apply: str,
    eligibility_requirements: List[str],
    benefits: str,
    required_documents: List[str],
    application_start_date: str,
    application_close_date: str,
    deadline_verified: bool,
    application_steps: List[str],
    official_application_url: str,
    official_source_url: str,
    last_verified_at: str,
    seva_setu_scheme_url: str,
    continue_application_url: str,
    preferences_url: str,
    update_summary: Optional[str] = None,
    completed_steps: Optional[List[str]] = None,
    pending_steps: Optional[List[str]] = None,
    current_progress_status: Optional[str] = None,
    is_test_email: bool = False,
) -> RenderedEmailContent:
    """
    Build responsive Gmail/Outlook/mobile-safe HTML email + plain-text fallback
    strictly from verified scheme facts without sensitive citizen fields.
    """
    meta = _TEMPLATE_META.get(notification_type, _TEMPLATE_META["scheme_update"])
    safe_official_app_url = _safe_url(official_application_url, seva_setu_scheme_url)
    safe_official_src_url = _safe_url(official_source_url, seva_setu_scheme_url)
    safe_scheme_url = _safe_url(seva_setu_scheme_url, preferences_url)
    safe_continue_url = _safe_url(continue_application_url, safe_scheme_url)
    safe_prefs_url = _safe_url(preferences_url, safe_scheme_url)

    docs = required_documents or ["Refer to the official portal checklist before submission."]
    elig = eligibility_requirements or ["Check official department guidelines for full eligibility conditions."]
    steps = application_steps or ["Review required documents and submit directly via the official government portal."]

    deadline_badge_text = (
        f"Verified Closing Date: {application_close_date}"
        if deadline_verified
        else f"Closing Date Status: {application_close_date}"
    )
    deadline_box_bg = "#ECFDF5" if deadline_verified else "#FFFBEB"
    deadline_box_border = "#10B981" if deadline_verified else "#F59E0B"
    deadline_box_text = "#065F46" if deadline_verified else "#92400E"

    def _render_list_items(items: List[str], ordered: bool = False) -> str:
        li = "".join(
            f'<li style="margin:0 0 6px 0;color:#1E293B;font-size:14px;line-height:1.5;">{_esc(item)}</li>'
            for item in items
        )
        tag = "ol" if ordered else "ul"
        return f'<{tag} style="margin:8px 0 0 0;padding-left:20px;">{li}</{tag}>'

    progress_html = ""
    if completed_steps or pending_steps or current_progress_status:
        comp_html = (
            f'<div style="margin-top:8px;"><strong style="color:#065F46;font-size:13px;">Completed / Ready:</strong>{_render_list_items(completed_steps)}</div>'
            if completed_steps
            else ""
        )
        pend_html = (
            f'<div style="margin-top:8px;"><strong style="color:#B45309;font-size:13px;">Pending Actions & Documents:</strong>{_render_list_items(pending_steps)}</div>'
            if pending_steps
            else ""
        )
        status_line = (
            f'<div style="font-size:13px;color:#334155;">Saved Application Status: <strong>{_esc(current_progress_status)}</strong></div>'
            if current_progress_status
            else ""
        )
        progress_html = f"""
        <tr>
          <td style="padding:0 28px 18px 28px;">
            <div style="background-color:#F8FAFC;border:1px solid #CBD5E1;border-left:4px solid #0F2744;border-radius:8px;padding:14px 16px;">
              <div style="font-size:13px;font-weight:700;color:#0F2744;text-transform:uppercase;letter-spacing:0.4px;margin-bottom:6px;">
                Application Progress Snapshot
              </div>
              {status_line}
              {comp_html}
              {pend_html}
            </div>
          </td>
        </tr>
        """

    update_html = ""
    if update_summary:
        update_html = f"""
        <tr>
          <td style="padding:0 28px 18px 28px;">
            <div style="background-color:#EFF6FF;border:1px solid #BFDBFE;border-radius:8px;padding:14px 16px;">
              <div style="font-size:12px;font-weight:700;color:#1E40AF;text-transform:uppercase;letter-spacing:0.4px;">
                Verified Update Summary
              </div>
              <p style="margin:6px 0 0 0;font-size:14px;line-height:1.55;color:#1E293B;">{_esc(update_summary)}</p>
            </div>
          </td>
        </tr>
        """

    test_banner_html = ""
    if is_test_email:
        test_banner_html = """
        <tr>
          <td style="background-color:#FEF3C7;border-bottom:1px solid #FDE68A;padding:10px 28px;font-size:12px;font-weight:700;color:#92400E;">
            [TEST EMAIL] Generated by SevaSetu AI to verify your notification preferences and delivery settings.
          </td>
        </tr>
        """

    html_body = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{_esc(subject)}</title>
</head>
<body style="margin:0;padding:0;background-color:#F1F5F9;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#0F172A;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:#F1F5F9;padding:24px 12px;">
    <tr>
      <td align="center">
        <table role="presentation" width="600" cellspacing="0" cellpadding="0" border="0" style="width:100%;max-width:600px;background-color:#FFFFFF;border-radius:14px;overflow:hidden;border:1px solid #E2E8F0;box-shadow:0 4px 16px rgba(15,39,68,0.08);">
          <!-- Navy & Teal Brand Header -->
          <tr>
            <td style="background-color:#0F2744;padding:22px 28px;border-bottom:4px solid #0D9488;">
              <div style="font-size:19px;font-weight:800;letter-spacing:0.5px;color:#FFFFFF;">{_esc(BRAND_NAME)}</div>
              <div style="margin-top:4px;font-size:12px;color:#99F6E4;font-weight:500;">{_esc(BRAND_TAGLINE)}</div>
            </td>
          </tr>
          {test_banner_html}
          <!-- Notification Type Badge & Headline -->
          <tr>
            <td style="padding:24px 28px 14px 28px;">
              <span style="display:inline-block;background-color:{meta['accent_bg']};color:{meta['accent_text']};font-size:11px;font-weight:700;padding:4px 10px;border-radius:999px;letter-spacing:0.5px;">
                {_esc(meta['badge'])}
              </span>
              <p style="margin:14px 0 6px 0;font-size:14px;color:#475569;">Dear {_esc(recipient_name)},</p>
              <h1 style="margin:0 0 8px 0;font-size:21px;line-height:1.3;font-weight:800;color:#0F2744;">
                {_esc(scheme_name)}
              </h1>
              <p style="margin:0;font-size:13px;font-weight:600;color:#0D9488;">
                {_esc(department)} &bull; {_esc(meta['headline'])}
              </p>
            </td>
          </tr>

          <!-- Highlighted Deadline Box -->
          <tr>
            <td style="padding:0 28px 18px 28px;">
              <div style="background-color:{deadline_box_bg};border:1px solid {deadline_box_border};border-radius:10px;padding:12px 16px;">
                <div style="font-size:13px;font-weight:700;color:{deadline_box_text};">
                  {_esc(deadline_badge_text)}
                </div>
                <div style="margin-top:4px;font-size:12px;color:#334155;">
                  <strong>Application Opening Date:</strong> {_esc(application_start_date)} &nbsp;|&nbsp;
                  <strong>Closing Date:</strong> {_esc(application_close_date)}
                </div>
              </div>
            </td>
          </tr>

          {update_html}
          {progress_html}

          <!-- Overview, Eligibility, Benefits -->
          <tr>
            <td style="padding:0 28px 16px 28px;">
              <h2 style="margin:0 0 6px 0;font-size:15px;color:#0F2744;border-bottom:1px solid #E2E8F0;padding-bottom:6px;">Scheme Overview &amp; Benefits</h2>
              <p style="margin:8px 0;font-size:14px;line-height:1.55;color:#1E293B;">{_esc(short_description)}</p>
              <p style="margin:8px 0;font-size:14px;line-height:1.55;color:#1E293B;"><strong>Who Can Apply:</strong> {_esc(who_can_apply)}</p>
              <p style="margin:8px 0;font-size:14px;line-height:1.55;color:#0F766E;"><strong>Benefits Provided:</strong> {_esc(benefits)}</p>
            </td>
          </tr>

          <tr>
            <td style="padding:0 28px 16px 28px;">
              <h2 style="margin:0 0 6px 0;font-size:15px;color:#0F2744;border-bottom:1px solid #E2E8F0;padding-bottom:6px;">Eligibility Requirements</h2>
              {_render_list_items(elig, ordered=False)}
            </td>
          </tr>

          <tr>
            <td style="padding:0 28px 16px 28px;">
              <h2 style="margin:0 0 6px 0;font-size:15px;color:#0F2744;border-bottom:1px solid #E2E8F0;padding-bottom:6px;">Required Document Checklist</h2>
              {_render_list_items(docs, ordered=False)}
            </td>
          </tr>

          <tr>
            <td style="padding:0 28px 20px 28px;">
              <h2 style="margin:0 0 6px 0;font-size:15px;color:#0F2744;border-bottom:1px solid #E2E8F0;padding-bottom:6px;">Step-by-Step Application Procedure</h2>
              {_render_list_items(steps, ordered=True)}
            </td>
          </tr>

          <!-- CTA Buttons -->
          <tr>
            <td style="padding:4px 28px 24px 28px;">
              <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="width:100%;">
                <tr>
                  <td style="padding-bottom:10px;">
                    <a href="{_esc(safe_continue_url)}" target="_blank" rel="noreferrer"
                       style="display:inline-block;background-color:#0D9488;color:#FFFFFF;text-decoration:none;font-size:14px;font-weight:700;padding:12px 20px;border-radius:8px;margin-right:10px;">
                      Continue Application in SevaSetu AI
                    </a>
                    <a href="{_esc(safe_official_app_url)}" target="_blank" rel="noreferrer"
                       style="display:inline-block;background-color:#0F2744;color:#FFFFFF;text-decoration:none;font-size:14px;font-weight:700;padding:12px 20px;border-radius:8px;">
                      Official Government Portal
                    </a>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Official Source & Verification Metadata -->
          <tr>
            <td style="background-color:#F8FAFC;border-top:1px solid #E2E8F0;padding:18px 28px;font-size:12px;line-height:1.6;color:#475569;">
              <div><strong>Official Information Source:</strong> <a href="{_esc(safe_official_src_url)}" style="color:#0D9488;">{_esc(safe_official_src_url)}</a></div>
              <div><strong>View in SevaSetu AI:</strong> <a href="{_esc(safe_scheme_url)}" style="color:#0D9488;">{_esc(safe_scheme_url)}</a></div>
              <div><strong>Last Verified Date:</strong> {_esc(last_verified_at)} &nbsp;|&nbsp; <strong>Deadline Verified:</strong> {"Yes" if deadline_verified else "Unconfirmed / Check Official Portal"}</div>
              <div style="margin-top:8px;color:#64748B;">
                Advisory Notice: SevaSetu AI shares verified official guidance only. Final eligibility, dates, and approvals rest strictly with the competent government authority.
              </div>
              <div style="margin-top:10px;">
                <a href="{_esc(safe_prefs_url)}" style="color:#0F2744;font-weight:700;">Manage Notification Preferences</a>
              </div>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""

    text_lines = [
        f"{BRAND_NAME} — {BRAND_TAGLINE}",
        f"[{meta['badge']}]",
        f"Subject: {subject}",
        "",
        f"Dear {recipient_name},",
        f"Scheme Name: {scheme_name}",
        f"Government Department: {department}",
        f"Short Description: {short_description}",
        f"Who Can Apply: {who_can_apply}",
        f"Benefits Provided: {benefits}",
        "",
        f"Application Starting Date: {application_start_date}",
        f"Application Closing Date: {application_close_date} (Verified: {'Yes' if deadline_verified else 'No / Unconfirmed'})",
    ]
    if update_summary:
        text_lines.extend(["", f"Verified Update Summary: {update_summary}"])
    if current_progress_status or completed_steps or pending_steps:
        text_lines.extend(["", f"Saved Application Status: {current_progress_status or 'In Progress'}"])
        if completed_steps:
            text_lines.append("Completed / Ready Steps:")
            text_lines.extend([f"- {item}" for item in completed_steps])
        if pending_steps:
            text_lines.append("Pending Steps & Documents:")
            text_lines.extend([f"- {item}" for item in pending_steps])

    text_lines.extend(["", "Eligibility Requirements:"])
    text_lines.extend([f"- {item}" for item in elig])
    text_lines.extend(["", "Required Documents:"])
    text_lines.extend([f"- {item}" for item in docs])
    text_lines.extend(["", "How to Apply:"])
    text_lines.extend([f"{idx}. {step}" for idx, step in enumerate(steps, 1)])
    text_lines.extend(
        [
            "",
            f"Official Government Application Link: {safe_official_app_url}",
            f"Official Information Source: {safe_official_src_url}",
            f"Continue Application in SevaSetu AI: {safe_continue_url}",
            f"View Scheme in SevaSetu AI: {safe_scheme_url}",
            f"Last Verified Date: {last_verified_at}",
            f"Manage Notification Preferences: {safe_prefs_url}",
        ]
    )

    text_body = "\n".join(text_lines)
    summary_text = update_summary or f"{scheme_name}: {deadline_badge_text}"
    return RenderedEmailContent(
        subject=subject,
        html_body=html_body,
        text_body=text_body,
        summary_text=summary_text[:500],
    )
