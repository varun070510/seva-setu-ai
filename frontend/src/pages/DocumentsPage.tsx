import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  CalendarClock,
  CheckCircle2,
  ExternalLink,
  FileSearch,
  Loader2,
  RefreshCw,
  ShieldAlert,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { api } from "../api/client";
import { AppShell } from "../components/layout/AppShell";
import { Alert, Badge, Button, Card, CardContent, CardHeader, Input, Select } from "../components/ui/primitives";
import { useAuth } from "../context/AuthContext";
import { DocumentAnalyzeResponse, SchemeSummary, SupportedLanguage, UploadedDocument } from "../types";

const UI_TEXT: Record<SupportedLanguage, Record<string, string>> = {
  en: {
    signInTitle: "Sign In to Use Document Intelligence (OCR)",
    signInDesc: "Upload PDF, JPG, JPEG, or PNG documents to extract details, check expiry & renewal rules, and verify scheme readiness.",
    signInBtn: "Sign In / Register",
    title: "Document Intelligence & Validity Analyzer",
    subtitle: "Upload any Indian government document (PDF, JPG, PNG) to extract fields, issue & expiry dates, renewal steps, and check scheme readiness.",
    noticeTitle: "Important Verification Notice",
    noticeBody: "OCR extracts text for citizen convenience, validity estimation, and checklist comparison. It does NOT officially authenticate any government document.",
    uploadHeader: "Upload Any Government Document (Max 10 MB)",
    uploading: "Analyzing document via OCR...",
    uploadPrompt: "Click to upload PDF, JPG, JPEG, or PNG",
    uploadHint: "Supports Income/Caste Certificates, Driving Licence, Aadhaar, PAN, Voter ID, Passport, Ration Card, Marksheets & Land Records.",
    uploadedDocs: "Uploaded Documents",
    noneUploaded: "No documents uploaded yet.",
    analysisTitle: "Extracted Document Details, Expiry & Renewal",
    noDocSelected: "Upload or select a document on the left to inspect all extracted details, expiry date, and renewal instructions.",
    validityStatus: "Validity Status",
    issueDate: "Issue Date",
    expiryDate: "Expiry / Valid Until",
    daysRemaining: "Days Remaining",
    daysOverdue: "Days Expired",
    printedLabel: "Printed on Document",
    estimatedLabel: "Standard Validity Rule",
    confirmedLabel: "Citizen Confirmed",
    holderName: "Holder Name",
    guardianName: "Father / Spouse / Guardian",
    docNumber: "Document / Certificate No.",
    issuingAuth: "Issuing Authority",
    dob: "Date of Birth",
    gender: "Gender",
    state: "State",
    income: "Annual Income",
    category: "Caste / Category",
    percentage: "Score / Percentage",
    pincode: "PIN Code",
    address: "Address",
    renewalGuide: "Validity Rule & Renewal Process",
    renewalFee: "Official Fee",
    openRenewalPortal: "Open Official Renewal Portal",
    rawOcr: "Raw OCR Extracted Text",
    noRawText: "(No readable text detected in document)",
    compareTitle: "Correct Details & Check Scheme Completeness",
    targetScheme: "Compare Against Target Government Scheme",
    docTypeLabel: "Detected / Corrected Document Type",
    incomeEdit: "Annual Income (₹) (Editable)",
    stateEdit: "State (Editable)",
    issueEdit: "Issue Date (DD/MM/YYYY)",
    expiryEdit: "Expiry Date (DD/MM/YYYY) (Editable)",
    analyzingBtn: "Analyzing...",
    checkBtn: "Save Corrections & Check Completeness",
    readinessTitle: "Checklist Readiness",
    covered: "Covered",
    potentialIssues: "Expiry & Validity Alerts",
    matchedReq: "Matched Requirements",
    noneMatched: "None matched yet",
    stillNeeded: "Still Needed",
    statusActive: "Active / Valid",
    statusExpiring: "Expiring Soon — Renew Now",
    statusExpired: "Expired — Renewal Required",
    statusNoExpiry: "No Fixed Expiry / Lifetime Valid",
    statusVerify: "Verify Validity on Official Portal",
    uploadErr: "Document upload or OCR extraction failed.",
    analyzeErr: "Failed to analyze document against scheme checklist.",
    deleteErr: "Could not delete document.",
  },
  kn: {
    signInTitle: "ದಾಖಲೆ ಬುದ್ಧಿಮತ್ತೆ (OCR) ಬಳಸಲು ಸೈನ್ ಇನ್ ಮಾಡಿ",
    signInDesc: "ವಿವರಗಳು, ಅವಧಿ ಮುಕ್ತಾಯ ದಿನಾಂಕ ಮತ್ತು ನವೀಕರಣ ನಿಯಮಗಳನ್ನು ಪಡೆಯಲು PDF, JPG ಅಥವಾ PNG ದಾಖಲೆಗಳನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
    signInBtn: "ಸೈನ್ ಇನ್ / ನೋಂದಣಿ",
    title: "ದಾಖಲೆ ಬುದ್ಧಿಮತ್ತೆ ಮತ್ತು ಮಾನ್ಯತೆ ವಿಶ್ಲೇಷಕ",
    subtitle: "ಯಾವುದೇ ಸರ್ಕಾರಿ ದಾಖಲೆಯನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ವಿವರಗಳು, ನೀಡಿಕೆ/ಮುಕ್ತಾಯ ದಿನಾಂಕ, ನವೀಕರಣ ವಿಧಾನ ಮತ್ತು ಯೋಜನೆ ಅರ್ಹತೆಯನ್ನು ಪರಿಶೀಲಿಸಿ.",
    noticeTitle: "ಮುಖ್ಯ ಪರಿಶೀಲನಾ ಸೂಚನೆ",
    noticeBody: "OCR ನಾಗರಿಕರ ಅನುಕೂಲಕ್ಕಾಗಿ ಪಠ್ಯ ಮತ್ತು ಮಾನ್ಯತೆಯನ್ನು ಮಾತ್ರ ವಿಶ್ಲೇಷಿಸುತ್ತದೆ. ಇದು ದಾಖಲೆಗಳನ್ನು ಅಧಿಕೃತವಾಗಿ ದೃಢೀಕರಿಸುವುದಿಲ್ಲ.",
    uploadHeader: "ಸರ್ಕಾರಿ ದಾಖಲೆ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ (ಗರಿಷ್ಠ 10 MB)",
    uploading: "OCR ಮೂಲಕ ದಾಖಲೆ ವಿಶ್ಲೇಷಿಸಲಾಗುತ್ತಿದೆ...",
    uploadPrompt: "PDF, JPG, JPEG ಅಥವಾ PNG ಅಪ್‌ಲೋಡ್ ಮಾಡಲು ಕ್ಲಿಕ್ ಮಾಡಿ",
    uploadHint: "ಆದಾಯ/ಜಾತಿ ಪ್ರಮಾಣಪತ್ರ, ಡ್ರೈವಿಂಗ್ ಲೈಸೆನ್ಸ್, ಆಧಾರ್, ಪ್ಯಾನ್, ವೋಟರ್ ಐಡಿ, ಪಾಸ್‌ಪೋರ್ಟ್, ರೇಷನ್ ಕಾರ್ಡ್ ಮತ್ತು ಅಂಕಪಟ್ಟಿ ಬೆಂಬಲಿಸುತ್ತದೆ.",
    uploadedDocs: "ಅಪ್‌ಲೋಡ್ ಮಾಡಿದ ದಾಖಲೆಗಳು",
    noneUploaded: "ಇನ್ನೂ ಯಾವುದೇ ದಾಖಲೆಗಳನ್ನು ಅಪ್‌ಲೋಡ್ ಮಾಡಿಲ್ಲ.",
    analysisTitle: "ದಾಖಲೆಯ ವಿವರಗಳು, ಅವಧಿ ಮುಕ್ತಾಯ ಮತ್ತು ನವೀಕರಣ",
    noDocSelected: "ಎಲ್ಲಾ ವಿವರಗಳು, ಅವಧಿ ಮುಕ್ತಾಯ ದಿನಾಂಕ ಮತ್ತು ನವೀಕರಣ ಮಾಹಿತಿಯನ್ನು ನೋಡಲು ಎಡಭಾಗದಲ್ಲಿ ದಾಖಲೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ ಅಥವಾ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
    validityStatus: "ಮಾನ್ಯತೆ ಸ್ಥಿತಿ",
    issueDate: "ನೀಡಿದ ದಿನಾಂಕ",
    expiryDate: "ಮುಕ್ತಾಯ / ಮಾನ್ಯ ದಿನಾಂಕ",
    daysRemaining: "ಉಳಿದ ದಿನಗಳು",
    daysOverdue: "ಮುಕ್ತಾಯವಾದ ದಿನಗಳು",
    printedLabel: "ದಾಖಲೆಯಲ್ಲಿ ಮುದ್ರಿತ",
    estimatedLabel: "ಸಾಮಾನ್ಯ ನಿಯಮ ಅಂದಾಜು",
    confirmedLabel: "ನಾಗರಿಕ ದೃಢೀಕೃತ",
    holderName: "ದಾಖಲೆದಾರರ ಹೆಸರು",
    guardianName: "ತಂದೆ / ಪತಿ / ಪೋಷಕರ ಹೆಸರು",
    docNumber: "ದಾಖಲೆ / ಪ್ರಮಾಣಪತ್ರ ಸಂಖ್ಯೆ",
    issuingAuth: "ನೀಡಿದ ಪ್ರಾಧಿಕಾರ",
    dob: "ಜನ್ಮ ದಿನಾಂಕ",
    gender: "ಲಿಂಗ",
    state: "ರಾಜ್ಯ",
    income: "ವಾರ್ಷಿಕ ಆದಾಯ",
    category: "ಜಾತಿ / ವರ್ಗ",
    percentage: "ಅಂಕಗಳು / ಶೇಕಡಾವಾರು",
    pincode: "ಪಿನ್ ಕೋಡ್",
    address: "ವಿಳಾಸ",
    renewalGuide: "ಮಾನ್ಯತೆ ನಿಯಮ ಮತ್ತು ನವೀಕರಣ ವಿಧಾನ",
    renewalFee: "ಅಧಿಕೃತ ಶುಲ್ಕ",
    openRenewalPortal: "ಅಧಿಕೃತ ನವೀಕರಣ ಪೋರ್ಟಲ್ ತೆರೆಯಿರಿ",
    rawOcr: "OCR ಪಠ್ಯ ವಿವರ",
    noRawText: "(ದಾಖಲೆಯಲ್ಲಿ ಓದಬಹುದಾದ ಪಠ್ಯ ಕಂಡುಬಂದಿಲ್ಲ)",
    compareTitle: "ವಿವರಗಳನ್ನು ತಿದ್ದುಪಡಿ ಮಾಡಿ ಮತ್ತು ಯೋಜನೆ ಪರಿಶೀಲಿಸಿ",
    targetScheme: "ಸರ್ಕಾರಿ ಯೋಜನೆಯೊಂದಿಗೆ ಹೋಲಿಸಿ",
    docTypeLabel: "ಪತ್ತೆಯಾದ / ಸರಿಪಡಿಸಿದ ದಾಖಲೆ ಪ್ರಕಾರ",
    incomeEdit: "ವಾರ್ಷಿಕ ಆದಾಯ (₹)",
    stateEdit: "ರಾಜ್ಯ",
    issueEdit: "ನೀಡಿದ ದಿನಾಂಕ (DD/MM/YYYY)",
    expiryEdit: "ಮುಕ್ತಾಯ ದಿನಾಂಕ (DD/MM/YYYY)",
    analyzingBtn: "ವಿಶ್ಲೇಷಿಸಲಾಗುತ್ತಿದೆ...",
    checkBtn: "ತಿದ್ದುಪಡಿ ಉಳಿಸಿ ಮತ್ತು ಪರಿಶೀಲಿಸಿ",
    readinessTitle: "ದಾಖಲೆ ಸಿದ್ಧತೆ",
    covered: "ಪೂರ್ಣಗೊಂಡಿದೆ",
    potentialIssues: "ಅವಧಿ ಮುಕ್ತಾಯ ಮತ್ತು ಮಾನ್ಯತೆ ಎಚ್ಚರಿಕೆಗಳು",
    matchedReq: "ಹೊಂದಾಣಿಕೆಯಾದ ದಾಖಲೆಗಳು",
    noneMatched: "ಇನ್ನೂ ಯಾವುದೂ ಹೊಂದಾಣಿಕೆಯಾಗಿಲ್ಲ",
    stillNeeded: "ಇನ್ನೂ ಬೇಕಾಗಿರುವ ದಾಖಲೆಗಳು",
    statusActive: "ಸಕ್ರಿಯ / ಮಾನ್ಯವಾಗಿದೆ",
    statusExpiring: "ಶೀಘ್ರ ಮುಕ್ತಾಯವಾಗಲಿದೆ — ನವೀಕರಿಸಿ",
    statusExpired: "ಅವಧಿ ಮುಗಿದಿದೆ — ನವೀಕರಣ ಅಗತ್ಯವಿದೆ",
    statusNoExpiry: "ನಿರ್ದಿಷ್ಟ ಮುಕ್ತಾಯವಿಲ್ಲ / ಆಜೀವ ಮಾನ್ಯ",
    statusVerify: "ಅಧಿಕೃತ ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ಮಾನ್ಯತೆ ಪರಿಶೀಲಿಸಿ",
    uploadErr: "ದಾಖಲೆ ಅಪ್‌ಲೋಡ್ ಅಥವಾ OCR ವಿಫಲವಾಗಿದೆ.",
    analyzeErr: "ಯೋಜನೆಯ ಪಟ್ಟಿಯೊಂದಿಗೆ ದಾಖಲೆ ವಿಶ್ಲೇಷಿಸಲು ವಿಫಲವಾಗಿದೆ.",
    deleteErr: "ದಾಖಲೆಯನ್ನು ಅಳಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.",
  },
  hi: {
    signInTitle: "दस्तावेज़ इंटेलिजेंस (OCR) उपयोग करने के लिए लॉग इन करें",
    signInDesc: "विवरण, एक्सपायरी तिथि और नवीनीकरण नियम जानने तथा योजना जांच के लिए PDF, JPG या PNG अपलोड करें।",
    signInBtn: "लॉग इन / पंजीकरण करें",
    title: "दस्तावेज़ इंटेलिजेंस और वैधता विश्लेषक",
    subtitle: "कोई भी सरकारी दस्तावेज़ (PDF, JPG, PNG) अपलोड करें और विवरण, जारी/समाप्ति तिथि, नवीनीकरण प्रक्रिया व योजना पात्रता देखें।",
    noticeTitle: "महत्वपूर्ण सत्यापन सूचना",
    noticeBody: "OCR केवल सुविधा, वैधता अनुमान और दस्तावेज़ तुलना के लिए पाठ निकालता है। यह किसी सरकारी दस्तावेज़ को आधिकारिक रूप से प्रमाणित नहीं करता।",
    uploadHeader: "कोई भी सरकारी दस्तावेज़ अपलोड करें (अधिकतम 10 MB)",
    uploading: "OCR से दस्तावेज़ का विश्लेषण हो रहा है...",
    uploadPrompt: "PDF, JPG, JPEG या PNG अपलोड करने के लिए क्लिक करें",
    uploadHint: "आय/जाति प्रमाण पत्र, ड्राइविंग लाइसेंस, आधार, पैन, वोटर आईडी, पासपोर्ट, राशन कार्ड, मार्कशीट और भूमि रिकॉर्ड समर्थित हैं।",
    uploadedDocs: "अपलोड किए गए दस्तावेज़",
    noneUploaded: "अभी तक कोई दस्तावेज़ अपलोड नहीं किया गया है।",
    analysisTitle: "निकाले गए दस्तावेज़ विवरण, समाप्ति तिथि और नवीनीकरण",
    noDocSelected: "सभी विवरण, एक्सपायरी तिथि और नवीनीकरण जानकारी देखने के लिए बाईं ओर से दस्तावेज़ अपलोड या चुनें।",
    validityStatus: "वैधता स्थिति",
    issueDate: "जारी होने की तिथि",
    expiryDate: "समाप्ति / वैधता तिथि",
    daysRemaining: "शेष दिन",
    daysOverdue: "समाप्त हुए दिन",
    printedLabel: "दस्तावेज़ पर मुद्रित",
    estimatedLabel: "मानक नियम अनुमान",
    confirmedLabel: "नागरिक द्वारा पुष्ट",
    holderName: "धारक का नाम",
    guardianName: "पिता / पति / अभिभावक का नाम",
    docNumber: "दस्तावेज़ / प्रमाण पत्र संख्या",
    issuingAuth: "जारीकर्ता प्राधिकरण",
    dob: "जन्म तिथि",
    gender: "लिंग",
    state: "राज्य",
    income: "वार्षिक आय",
    category: "जाति / श्रेणी",
    percentage: "अंक / प्रतिशत",
    pincode: "पिन कोड",
    address: "पता",
    renewalGuide: "वैधता नियम और नवीनीकरण प्रक्रिया",
    renewalFee: "आधिकारिक शुल्क",
    openRenewalPortal: "आधिकारिक नवीनीकरण पोर्टल खोलें",
    rawOcr: "कच्चा OCR पाठ",
    noRawText: "(दस्तावेज़ में पठनीय पाठ नहीं मिला)",
    compareTitle: "विवरण सुधारें और योजना पूर्णता जांचें",
    targetScheme: "सरकारी योजना से तुलना करें",
    docTypeLabel: "पहचाना / सुधारा गया दस्तावेज़ प्रकार",
    incomeEdit: "वार्षिक आय (₹) (संपादन योग्य)",
    stateEdit: "राज्य (संपादन योग्य)",
    issueEdit: "जारी तिथि (DD/MM/YYYY)",
    expiryEdit: "समाप्ति तिथि (DD/MM/YYYY) (संपादन योग्य)",
    analyzingBtn: "विश्लेषण हो रहा है...",
    checkBtn: "सुधार सहेजें और पूर्णता जांचें",
    readinessTitle: "चेकलिस्ट तैयारी",
    covered: "पूर्ण",
    potentialIssues: "समाप्ति और वैधता चेतावनी",
    matchedReq: "मिलान हुई आवश्यकताएँ",
    noneMatched: "अभी कोई मिलान नहीं",
    stillNeeded: "अभी आवश्यक दस्तावेज़",
    statusActive: "सक्रिय / वैध",
    statusExpiring: "जल्द समाप्त होने वाला है — नवीनीकरण करें",
    statusExpired: "समाप्त हो चुका है — नवीनीकरण आवश्यक",
    statusNoExpiry: "कोई निश्चित समाप्ति नहीं / आजीवन वैध",
    statusVerify: "आधिकारिक पोर्टल पर वैधता जांचें",
    uploadErr: "दस्तावेज़ अपलोड या OCR निष्कर्षण विफल रहा।",
    analyzeErr: "योजना चेकलिस्ट के विरुद्ध विश्लेषण विफल रहा।",
    deleteErr: "दस्तावेज़ हटाया नहीं जा सका।",
  },
};

const DOC_TYPE_OPTIONS: Array<{ value: string; labels: Record<SupportedLanguage, string> }> = [
  { value: "income_certificate", labels: { en: "Income Certificate", kn: "ಆದಾಯ ಪ್ರಮಾಣಪತ್ರ", hi: "आय प्रमाण पत्र" } },
  { value: "caste_certificate", labels: { en: "Caste Certificate", kn: "ಜಾತಿ ಪ್ರಮಾಣಪತ್ರ", hi: "जाति प्रमाण पत्र" } },
  { value: "driving_licence", labels: { en: "Driving Licence", kn: "ಡ್ರೈವಿಂಗ್ ಲೈಸೆನ್ಸ್", hi: "ड्राइविंग लाइसेंस" } },
  { value: "aadhaar_card", labels: { en: "Aadhaar Card", kn: "ಆಧಾರ್ ಕಾರ್ಡ್", hi: "आधार कार्ड" } },
  { value: "pan_card", labels: { en: "PAN Card", kn: "ಪ್ಯಾನ್ ಕಾರ್ಡ್", hi: "पैन कार्ड" } },
  { value: "voter_id", labels: { en: "Voter ID (EPIC)", kn: "ಮತದಾರರ ಗುರುತಿನ ಚೀಟಿ", hi: "वोटर आईडी (EPIC)" } },
  { value: "passport", labels: { en: "Passport", kn: "ಪಾಸ್‌ಪೋರ್ಟ್", hi: "पासपोर्ट" } },
  { value: "ration_card", labels: { en: "Ration / BPL Card", kn: "ರೇಷನ್ / BPL ಕಾರ್ಡ್", hi: "राशन / BPL कार्ड" } },
  { value: "marksheet", labels: { en: "Academic Marksheet", kn: "ಶೈಕ್ಷಣಿಕ ಅಂಕಪಟ್ಟಿ", hi: "शैक्षणिक मार्कशीट" } },
  { value: "land_record", labels: { en: "Land Ownership Record", kn: "ಭೂ ದಾಖಲೆ (RTC)", hi: "भूमि रिकॉर्ड" } },
  { value: "bank_passbook", labels: { en: "Bank Passbook", kn: "ಬ್ಯಾಂಕ್ ಪಾಸ್‌ಬುಕ್", hi: "बैंक पासबुक" } },
  { value: "birth_certificate", labels: { en: "Birth Certificate", kn: "ಜನನ ಪ್ರಮಾಣಪತ್ರ", hi: "जन्म प्रमाण पत्र" } },
  { value: "age_or_id_proof", labels: { en: "Age / Identity Proof", kn: "ವಯಸ್ಸು / ಗುರುತಿನ ಪುರಾವೆ", hi: "आयु / पहचान प्रमाण" } },
  { value: "general_document", labels: { en: "General Document", kn: "ಸಾಮಾನ್ಯ ದಾಖಲೆ", hi: "सामान्य दस्तावेज़" } },
];

export const DocumentsPage: React.FC = () => {
  const { user, language } = useAuth();
  const tx = UI_TEXT[language] || UI_TEXT.en;

  const [docs, setDocs] = useState<UploadedDocument[]>([]);
  const [schemes, setSchemes] = useState<SchemeSummary[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string>("");
  const [selectedSchemeId, setSelectedSchemeId] = useState<string>("csss-pm-usp");

  const [docTypeEdit, setDocTypeEdit] = useState("");
  const [incomeEdit, setIncomeEdit] = useState("");
  const [stateEdit, setStateEdit] = useState("");
  const [issueDateEdit, setIssueDateEdit] = useState("");
  const [expiryDateEdit, setExpiryDateEdit] = useState("");

  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysis, setAnalysis] = useState<DocumentAnalyzeResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadDocs = async () => {
    if (!user) return;
    const res = await api.get<UploadedDocument[]>("/api/documents");
    setDocs(res.data);
    if (res.data.length > 0 && !selectedDocId) {
      selectDocForEdit(res.data[0]);
    }
  };

  useEffect(() => {
    api.get<SchemeSummary[]>("/api/schemes").then((res) => setSchemes(res.data)).catch(() => {});
    loadDocs().catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const selectDocForEdit = (doc: UploadedDocument) => {
    setSelectedDocId(doc.id);
    setDocTypeEdit(doc.document_type || "general_document");
    setIncomeEdit(
      doc.extracted_fields?.annual_income != null ? String(doc.extracted_fields.annual_income) : ""
    );
    setStateEdit(String(doc.extracted_fields?.state || ""));
    setIssueDateEdit(String(doc.extracted_fields?.issue_date || ""));
    setExpiryDateEdit(String(doc.extracted_fields?.expiry_date || ""));
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await api.post<UploadedDocument>("/api/documents/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setDocs((prev) => [res.data, ...prev]);
      selectDocForEdit(res.data);
      setAnalysis(null);
    } catch (err: any) {
      setError(err?.response?.data?.detail || tx.uploadErr);
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSchemeId) return;
    setAnalyzing(true);
    setError(null);
    try {
      const res = await api.post<DocumentAnalyzeResponse>("/api/documents/analyze", {
        document_id: selectedDocId || null,
        scheme_id: selectedSchemeId,
        corrected_fields: {
          document_type: docTypeEdit || "general_document",
          annual_income: incomeEdit ? Number(incomeEdit) : undefined,
          state: stateEdit || undefined,
          issue_date: issueDateEdit || undefined,
          expiry_date: expiryDateEdit || undefined,
        },
      });
      setAnalysis(res.data);
      await loadDocs();
    } catch (err: any) {
      setError(err?.response?.data?.detail || tx.analyzeErr);
    } finally {
      setAnalyzing(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await api.delete(`/api/documents/${id}`);
      setDocs((prev) => prev.filter((d) => d.id !== id));
      if (selectedDocId === id) {
        setSelectedDocId("");
        setAnalysis(null);
      }
    } catch {
      setError(tx.deleteErr);
    }
  };

  if (!user) {
    return (
      <AppShell>
        <Card>
          <CardContent className="py-12 text-center space-y-4">
            <FileSearch className="mx-auto h-10 w-10 text-teal-600" />
            <h2 className="text-xl font-bold text-[#0F2744]">{tx.signInTitle}</h2>
            <p className="text-sm text-slate-600 max-w-md mx-auto">{tx.signInDesc}</p>
            <Link to="/auth">
              <Button>{tx.signInBtn}</Button>
            </Link>
          </CardContent>
        </Card>
      </AppShell>
    );
  }

  const activeDoc = docs.find((d) => d.id === selectedDocId) || null;
  const fields: Record<string, any> = activeDoc?.extracted_fields || {};
  const validityStatus = String(fields.validity_status || "");
  const renewalInfo = fields.renewal_info as Record<string, any> | undefined;
  const expiryWarnings: string[] = Array.isArray(fields.expiry_warnings) ? fields.expiry_warnings : [];

  const getValidityBadge = () => {
    if (validityStatus === "expired") return <Badge variant="danger">{tx.statusExpired}</Badge>;
    if (validityStatus === "expiring_soon") return <Badge variant="warning">{tx.statusExpiring}</Badge>;
    if (validityStatus === "active") return <Badge variant="success">{tx.statusActive}</Badge>;
    if (validityStatus === "no_fixed_expiry") return <Badge variant="teal">{tx.statusNoExpiry}</Badge>;
    return <Badge variant="default">{tx.statusVerify}</Badge>;
  };

  const getDocTypeLabel = (code: string) => {
    const found = DOC_TYPE_OPTIONS.find((o) => o.value === code);
    return found ? found.labels[language] : code;
  };

  const detailItems: Array<{ label: string; value: string }> = activeDoc
    ? [
        { label: tx.holderName, value: fields.holder_name ? String(fields.holder_name) : "" },
        { label: tx.guardianName, value: fields.father_or_spouse_name ? String(fields.father_or_spouse_name) : "" },
        { label: tx.docNumber, value: fields.certificate_number ? String(fields.certificate_number) : "" },
        { label: tx.issuingAuth, value: fields.issuing_authority ? String(fields.issuing_authority) : "" },
        { label: tx.dob, value: fields.date_of_birth ? String(fields.date_of_birth) : "" },
        { label: tx.gender, value: fields.gender ? String(fields.gender) : "" },
        { label: tx.state, value: fields.state ? String(fields.state) : "" },
        {
          label: tx.income,
          value: fields.annual_income != null ? `₹${Number(fields.annual_income).toLocaleString("en-IN")}` : "",
        },
        { label: tx.category, value: fields.caste_category ? String(fields.caste_category) : "" },
        {
          label: tx.percentage,
          value: fields.percentage_detected != null ? `${fields.percentage_detected}%` : "",
        },
        { label: tx.pincode, value: fields.pincode ? String(fields.pincode) : "" },
        { label: tx.address, value: fields.address ? String(fields.address) : "" },
      ].filter((item) => item.value !== "")
    : [];

  const expiryRuleText =
    renewalInfo?.validity_rule?.[language] ||
    renewalInfo?.validity_rule?.en ||
    "";
  const renewalSteps: string[] =
    renewalInfo?.renewal_steps?.[language] ||
    renewalInfo?.renewal_steps?.en ||
    [];

  return (
    <AppShell>
      <div>
        <h1 className="text-2xl font-bold text-[#0F2744] flex items-center gap-2">
          <FileSearch className="h-6 w-6 text-teal-600" />
          {tx.title}
        </h1>
        <p className="text-sm text-slate-600">{tx.subtitle}</p>
      </div>

      <Alert variant="warning" title={tx.noticeTitle}>
        {tx.noticeBody}
      </Alert>

      {error && <Alert variant="danger">{error}</Alert>}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Upload + Uploaded Docs List */}
        <div className="space-y-5 lg:col-span-5">
          <Card>
            <CardHeader className="font-bold text-[#0F2744]">{tx.uploadHeader}</CardHeader>
            <CardContent>
              <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50 p-6 text-center transition-colors hover:border-teal-500 hover:bg-teal-50/40">
                {uploading ? (
                  <Loader2 className="h-8 w-8 animate-spin text-teal-600" />
                ) : (
                  <UploadCloud className="h-8 w-8 text-teal-600" />
                )}
                <span className="mt-2 text-sm font-semibold text-[#0F2744]">
                  {uploading ? tx.uploading : tx.uploadPrompt}
                </span>
                <span className="mt-1 text-xs text-slate-500">{tx.uploadHint}</span>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={handleFileUpload}
                  className="hidden"
                  disabled={uploading}
                />
              </label>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="font-bold text-[#0F2744]">
              {tx.uploadedDocs} ({docs.length})
            </CardHeader>
            <CardContent className="space-y-2.5">
              {docs.length === 0 ? (
                <p className="text-xs text-slate-500">{tx.noneUploaded}</p>
              ) : (
                docs.map((d) => {
                  const st = d.extracted_fields?.validity_status;
                  return (
                    <div
                      key={d.id}
                      onClick={() => selectDocForEdit(d)}
                      className={`cursor-pointer rounded-xl border p-3 transition-all ${
                        selectedDocId === d.id
                          ? "border-teal-500 bg-teal-50/40"
                          : "border-slate-200 bg-white hover:bg-slate-50"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="text-sm font-semibold text-[#0F2744]">{d.filename}</div>
                          <div className="mt-1 flex flex-wrap gap-1.5 text-[11px]">
                            <Badge variant="info">{getDocTypeLabel(d.document_type)}</Badge>
                            {st === "expired" && <Badge variant="danger">{tx.statusExpired}</Badge>}
                            {st === "expiring_soon" && <Badge variant="warning">{tx.statusExpiring}</Badge>}
                            {st === "active" && <Badge variant="success">{tx.statusActive}</Badge>}
                          </div>
                        </div>
                        <button
                          type="button"
                          onClick={(ev) => {
                            ev.stopPropagation();
                            handleDelete(d.id);
                          }}
                          className="rounded-lg p-1.5 text-rose-600 hover:bg-rose-50"
                          title="Delete document"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </div>
                  );
                })
              )}
            </CardContent>
          </Card>
        </div>

        {/* Full Extracted Document Intelligence + Scheme Completeness */}
        <div className="space-y-5 lg:col-span-7">
          <Card>
            <CardHeader className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-bold text-[#0F2744] flex items-center gap-2">
                <CalendarClock className="h-4 w-4 text-teal-600" />
                {tx.analysisTitle}
              </span>
              {activeDoc && getValidityBadge()}
            </CardHeader>
            <CardContent className="space-y-4">
              {!activeDoc ? (
                <p className="text-xs text-slate-500">{tx.noDocSelected}</p>
              ) : (
                <>
                  {fields.ocr_warning && (
                    <Alert variant="warning">{String(fields.ocr_warning)}</Alert>
                  )}

                  {/* Expiry / Renewal Alerts */}
                  {expiryWarnings.length > 0 && (
                    <div className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-950 space-y-1">
                      <div className="font-bold flex items-center gap-1.5">
                        <AlertTriangle className="h-4 w-4 text-amber-600" /> {tx.potentialIssues}
                      </div>
                      {expiryWarnings.map((w, idx) => (
                        <div key={idx}>• {w}</div>
                      ))}
                    </div>
                  )}

                  {/* Issue & Expiry Dates Highlights */}
                  <div className="grid gap-3 sm:grid-cols-3">
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                      <div className="text-[11px] font-medium text-slate-500">{tx.issueDate}</div>
                      <div className="mt-0.5 text-sm font-bold text-[#0F2744]">
                        {fields.issue_date || "—"}
                      </div>
                    </div>
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                      <div className="text-[11px] font-medium text-slate-500">{tx.expiryDate}</div>
                      <div className="mt-0.5 text-sm font-bold text-[#0F2744]">
                        {fields.expiry_date || (validityStatus === "no_fixed_expiry" ? tx.statusNoExpiry : "—")}
                      </div>
                      {fields.expiry_source && (
                        <div className="mt-0.5 text-[10px] text-teal-700 font-medium">
                          {fields.expiry_source === "printed"
                            ? tx.printedLabel
                            : fields.expiry_source === "citizen_confirmed"
                            ? tx.confirmedLabel
                            : tx.estimatedLabel}
                        </div>
                      )}
                    </div>
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                      <div className="text-[11px] font-medium text-slate-500">
                        {typeof fields.days_until_expiry === "number" && fields.days_until_expiry < 0
                          ? tx.daysOverdue
                          : tx.daysRemaining}
                      </div>
                      <div className="mt-0.5 text-sm font-bold text-[#0F2744]">
                        {typeof fields.days_until_expiry === "number"
                          ? `${Math.abs(fields.days_until_expiry)} d`
                          : validityStatus === "no_fixed_expiry"
                          ? "∞"
                          : "—"}
                      </div>
                    </div>
                  </div>

                  {/* All Extracted Document Details Grid */}
                  {detailItems.length > 0 && (
                    <div className="grid gap-2.5 sm:grid-cols-2">
                      {detailItems.map((item) => (
                        <div
                          key={item.label}
                          className="rounded-xl border border-slate-200 bg-white px-3 py-2"
                        >
                          <div className="text-[11px] font-medium text-slate-500">{item.label}</div>
                          <div className="text-xs font-semibold text-slate-900 break-words">{item.value}</div>
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Renewal Details & Official Link */}
                  {renewalInfo && (
                    <div className="rounded-xl border border-teal-200 bg-teal-50/50 p-3.5 space-y-2 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-bold text-[#0F2744] flex items-center gap-1.5">
                          <RefreshCw className="h-3.5 w-3.5 text-teal-700" />
                          {tx.renewalGuide}
                        </span>
                        <Badge variant="teal">{renewalInfo.official_portal_name}</Badge>
                      </div>
                      {expiryRuleText && <p className="text-slate-700 leading-relaxed">{expiryRuleText}</p>}
                      {renewalInfo.renewal_fee && (
                        <p className="font-medium text-slate-800">
                          <span className="text-slate-500">{tx.renewalFee}: </span>
                          {renewalInfo.renewal_fee}
                        </p>
                      )}
                      {renewalSteps.length > 0 && (
                        <ol className="list-decimal pl-4 space-y-1 text-slate-700">
                          {renewalSteps.map((st, idx) => (
                            <li key={idx}>{st}</li>
                          ))}
                        </ol>
                      )}
                      {renewalInfo.official_renewal_url && (
                        <a
                          href={renewalInfo.official_renewal_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 font-semibold text-teal-700 underline hover:text-teal-900"
                        >
                          {tx.openRenewalPortal}: {renewalInfo.official_renewal_url}
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </div>
                  )}

                  <div>
                    <label className="mb-1 block text-xs font-semibold text-slate-700">
                      {tx.rawOcr} ({activeDoc.ocr_engine})
                    </label>
                    <pre className="max-h-32 overflow-y-auto whitespace-pre-wrap rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                      {activeDoc.extracted_text || tx.noRawText}
                    </pre>
                  </div>
                </>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="font-bold text-[#0F2744]">{tx.compareTitle}</CardHeader>
            <CardContent className="space-y-4">
              <form onSubmit={handleAnalyze} className="grid gap-3 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">{tx.targetScheme}</label>
                  <Select value={selectedSchemeId} onChange={(e) => setSelectedSchemeId(e.target.value)}>
                    {schemes.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </Select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">{tx.docTypeLabel}</label>
                  <Select value={docTypeEdit} onChange={(e) => setDocTypeEdit(e.target.value)}>
                    {DOC_TYPE_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.labels[language]}
                      </option>
                    ))}
                  </Select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">{tx.incomeEdit}</label>
                  <Input
                    type="number"
                    value={incomeEdit}
                    onChange={(e) => setIncomeEdit(e.target.value)}
                    placeholder="e.g., 150000"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">{tx.stateEdit}</label>
                  <Input value={stateEdit} onChange={(e) => setStateEdit(e.target.value)} placeholder="e.g., Karnataka" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">{tx.issueEdit}</label>
                  <Input value={issueDateEdit} onChange={(e) => setIssueDateEdit(e.target.value)} placeholder="DD/MM/YYYY" />
                </div>
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">{tx.expiryEdit}</label>
                  <Input value={expiryDateEdit} onChange={(e) => setExpiryDateEdit(e.target.value)} placeholder="DD/MM/YYYY" />
                </div>
                <div className="sm:col-span-2 flex justify-end">
                  <Button type="submit" disabled={analyzing}>
                    {analyzing ? tx.analyzingBtn : tx.checkBtn}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          {analysis && (
            <Card>
              <CardHeader className="flex flex-row items-center justify-between">
                <span className="font-bold text-[#0F2744]">
                  {tx.readinessTitle}: {analysis.scheme_name}
                </span>
                <Badge variant={analysis.completeness_percentage >= 80 ? "success" : "warning"}>
                  {analysis.completeness_percentage}% {tx.covered}
                </Badge>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <p className="text-slate-700">{analysis.feedback}</p>

                {analysis.warnings.length > 0 && (
                  <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900 space-y-1">
                    <div className="font-bold flex items-center gap-1.5">
                      <AlertTriangle className="h-4 w-4" /> {tx.potentialIssues}
                    </div>
                    {analysis.warnings.map((w, i) => (
                      <div key={i}>• {w}</div>
                    ))}
                  </div>
                )}

                <div className="grid gap-3 sm:grid-cols-2 text-xs">
                  <div className="rounded-xl bg-emerald-50 p-3">
                    <div className="font-bold text-emerald-800 mb-1 flex items-center gap-1">
                      <CheckCircle2 className="h-3.5 w-3.5" /> {tx.matchedReq}
                    </div>
                    {analysis.matched_requirements.length ? (
                      analysis.matched_requirements.map((m, i) => <div key={i}>• {m}</div>)
                    ) : (
                      <div className="text-slate-500">{tx.noneMatched}</div>
                    )}
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3">
                    <div className="font-bold text-slate-800 mb-1 flex items-center gap-1">
                      <ShieldAlert className="h-3.5 w-3.5 text-amber-600" /> {tx.stillNeeded}
                    </div>
                    {analysis.missing_requirements.map((m, i) => (
                      <div key={i}>• {m}</div>
                    ))}
                  </div>
                </div>
                <p className="text-[11px] text-slate-500">{analysis.verification_disclaimer}</p>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </AppShell>
  );
};
