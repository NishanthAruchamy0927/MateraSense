import { getLanguage, setLanguage, type InterfaceLanguage } from '../services/appSettings';

export type { InterfaceLanguage };

const en = {
  dashboard: 'Labour Dashboard', patients: 'Patient Records', labourCareGuide: 'Labour Care Guide', alerts: 'Alerts & Escalations', handover: 'Shift Reports', signals: 'Signal Analysis', ctgResearch: 'CTG Research', settings: 'Settings', language: 'Language', english: 'English', hindi: 'Hindi', gujarati: 'Gujarati', offline: 'Offline', online: 'Online', saveObservation: 'Save observation', saveOnDevice: 'Save on this device', validateValues: 'Validate Values', noClinicalTranslation: 'Clinical recommendations are not machine-translated; human approval is required.', paperFallback: 'Paper fallback instructions', printedRecord: 'Printable downtime record', alarmFatigue: 'Alert workload report', unacknowledged: 'Unacknowledged', resolved: 'Resolved', escalated: 'Escalated', missingObservation: 'Missing observation', overdue: 'Overdue', pendingSync: 'Pending sync', completeHandover: 'Complete handover', notClinicalDevice: 'Not a medical device',   syntheticData: 'Synthetic data only', allPatients: 'All patients', criticalReview: 'Critical review', needsReview: 'Needs review', stableStatus: 'Stable', searchPatientRanking: 'Search ID, label, or bed',} as const;

const hi: Record<keyof typeof en, string> = {
  dashboard: 'श्रम डैशबोर्ड', patients: 'रोगी रिकॉर्ड', labourCareGuide: 'प्रसूति देखभाल मार्गदर्शिका', alerts: 'अलर्ट और उन्नयन', handover: 'शिफ्ट रिपोर्ट', signals: 'सिग्नल विश्लेषण', ctgResearch: 'CTG शोध', settings: 'सेटिंग्स', language: 'भाषा', english: 'अंग्रेज़ी', hindi: 'हिन्दी', gujarati: 'गुजराती', offline: 'ऑफ़लाइन', online: 'ऑनलाइन', saveObservation: 'प्रेक्षण सहेजें', saveOnDevice: 'इस उपकरण पर सहेजें', validateValues: 'मान सत्यापित करें', noClinicalTranslation: 'क्लिनिकल अनुशंसाएँ मशीन-अनुवादित नहीं हैं; मानव स्वीकृति आवश्यक है।', paperFallback: 'पेपर फॉल्बैक निर्देश', printedRecord: 'प्रिंट करने योग्य डाउनटाइम रिकॉर्ड', alarmFatigue: 'अलर्ट कार्यभार रिपोर्ट', unacknowledged: 'अस्वीकृत', resolved: 'हल किया गया', escalated: 'उन्नत', missingObservation: 'प्रेक्षण अनुपलब्ध', overdue: 'अतिदेय', pendingSync: 'समन्वयन लंबित', completeHandover: 'हैंडओवर पूर्ण करें', notClinicalDevice: 'चिकित्सा उपकरण नहीं',   syntheticData: 'केवल सिंथेटिक डेटा', allPatients: 'सभी रोगी', criticalReview: 'गंभीर समीक्षा', needsReview: 'समीक्षा आवश्यक', stableStatus: 'स्थिर', searchPatientRanking: 'आईडी, लेबल या बिस्तर खोजें',};

const gu: Record<keyof typeof en, string> = {
  dashboard: 'પ્રસૂતિ ડેશબોર્ડ', patients: 'દર્દી રેકોર્ડ', labourCareGuide: 'પ્રસૂતિ સંભાળ માર્ગદર્શિકા', alerts: 'અલર્ટ અને વધારણ', handover: 'શિફ્ટ રિપોર્ટ', signals: 'સિગ્નલ વિશ્લેષણ', ctgResearch: 'CTG સંશોધન', settings: 'સેટિંગ્સ', language: 'ભાષા', english: 'અંગ્રેજી', hindi: 'હિન્દી', gujarati: 'ગુજરાતી', offline: 'ઓફલાઇન', online: 'ઓનલાઇન', saveObservation: 'નિરીક્ષણ સાચવો', saveOnDevice: 'આ ઉપકરણ પર સાચવો', validateValues: 'મૂલ્યો ચકાસો', noClinicalTranslation: 'ક્લિનિકલ ભલામણો મશીન-અનુવાદિત નથી; માનવ મંજૂરી જરૂરી છે.', paperFallback: 'પેપર ફૉલબેક સૂચનાઓ', printedRecord: 'પ્રિન્ટ કરી શકાય તેવો ડાઉનટાઇમ રેકોર્ડ', alarmFatigue: 'અલર્ટ કાર્યભાર અહેવાલ',   unacknowledged: 'અસ્વीकૃત', resolved: 'ઉકેલાયેલ', escalated: 'વધારેલ', missingObservation: 'નિરીક્ષણ ઉપલબ્ધ નથી', overdue: 'સમય વીતેલો', pendingSync: 'સિંક બાકી', completeHandover: 'હેન્ડઓવર પૂર્ણ કરો', notClinicalDevice: 'તબીબી ઉપકરણ નથી',   syntheticData: 'ફક્ત સિન્થેટિક ડેટા', allPatients: 'બધા દર્દીઓ', criticalReview: 'ગંભીર સમીક્ષા', needsReview: 'સમીક્ષા જરૂરી', stableStatus: 'સ્થિર', searchPatientRanking: 'આઈડી, લેબલ અથવા બેડ શોધો',};

const dictionaries = { en, hi, gu };

export function t(key: keyof typeof en, language?: InterfaceLanguage): string {
  const selected = language ?? getLanguage();
  return dictionaries[selected]?.[key] ?? dictionaries.en[key] ?? String(key);
}

export { getLanguage, setLanguage };
