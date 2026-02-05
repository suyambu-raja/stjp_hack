/**
 * i18n Configuration
 * ==================
 * Internationalization setup for EchoLive using react-i18next
 * 
 * Supported Languages:
 * - English (en) - Default
 * - Tamil (ta)
 * - Hindi (hi)
 * - Telugu (te)
 * - Spanish (es)
 * - French (fr)
 * - And more...
 */

import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import LanguageDetector from 'i18next-browser-languagedetector';

// Import translation files
import enTranslation from './locales/en.json';
import taTranslation from './locales/ta.json';
import hiTranslation from './locales/hi.json';
import teTranslation from './locales/te.json';
import esTranslation from './locales/es.json';
import frTranslation from './locales/fr.json';

// Language configuration with display names and flags
export const SUPPORTED_LANGUAGES = [
    { code: 'en', name: 'English', nativeName: 'English', flag: '🇺🇸', nllbCode: 'eng_Latn' },
    { code: 'ta', name: 'Tamil', nativeName: 'தமிழ்', flag: '🇮🇳', nllbCode: 'tam_Taml' },
    { code: 'hi', name: 'Hindi', nativeName: 'हिंदी', flag: '🇮🇳', nllbCode: 'hin_Deva' },
    { code: 'te', name: 'Telugu', nativeName: 'తెలుగు', flag: '🇮🇳', nllbCode: 'tel_Telu' },
    { code: 'kn', name: 'Kannada', nativeName: 'ಕನ್ನಡ', flag: '🇮🇳', nllbCode: 'kan_Knda' },
    { code: 'ml', name: 'Malayalam', nativeName: 'മലയാളം', flag: '🇮🇳', nllbCode: 'mal_Mlym' },
    { code: 'mr', name: 'Marathi', nativeName: 'मराठी', flag: '🇮🇳', nllbCode: 'mar_Deva' },
    { code: 'bn', name: 'Bengali', nativeName: 'বাংলা', flag: '🇮🇳', nllbCode: 'ben_Beng' },
    { code: 'gu', name: 'Gujarati', nativeName: 'ગુજરાતી', flag: '🇮🇳', nllbCode: 'guj_Gujr' },
    { code: 'pa', name: 'Punjabi', nativeName: 'ਪੰਜਾਬੀ', flag: '🇮🇳', nllbCode: 'pan_Guru' },
    { code: 'es', name: 'Spanish', nativeName: 'Español', flag: '🇪🇸', nllbCode: 'spa_Latn' },
    { code: 'fr', name: 'French', nativeName: 'Français', flag: '🇫🇷', nllbCode: 'fra_Latn' },
    { code: 'de', name: 'German', nativeName: 'Deutsch', flag: '🇩🇪', nllbCode: 'deu_Latn' },
    { code: 'ja', name: 'Japanese', nativeName: '日本語', flag: '🇯🇵', nllbCode: 'jpn_Jpan' },
    { code: 'zh', name: 'Chinese', nativeName: '中文', flag: '🇨🇳', nllbCode: 'zho_Hans' },
    { code: 'ko', name: 'Korean', nativeName: '한국어', flag: '🇰🇷', nllbCode: 'kor_Hang' },
    { code: 'ar', name: 'Arabic', nativeName: 'العربية', flag: '🇸🇦', nllbCode: 'arb_Arab', rtl: true },
    { code: 'pt', name: 'Portuguese', nativeName: 'Português', flag: '🇧🇷', nllbCode: 'por_Latn' },
    { code: 'ru', name: 'Russian', nativeName: 'Русский', flag: '🇷🇺', nllbCode: 'rus_Cyrl' },
    { code: 'it', name: 'Italian', nativeName: 'Italiano', flag: '🇮🇹', nllbCode: 'ita_Latn' },
];

// Translation resources
const resources = {
    en: { translation: enTranslation },
    ta: { translation: taTranslation },
    hi: { translation: hiTranslation },
    te: { translation: teTranslation },
    es: { translation: esTranslation },
    fr: { translation: frTranslation },
    // Add more languages here as you create their translation files
};

// Initialize i18next
i18n
    // Detect user language from browser/localStorage
    .use(LanguageDetector)
    // Pass the i18n instance to react-i18next
    .use(initReactI18next)
    // Initialize configuration
    .init({
        resources,
        fallbackLng: 'en', // Fallback to English if translation not found
        debug: false, // Set to true for development debugging

        interpolation: {
            escapeValue: false, // React already escapes values
        },

        // Language detection options
        detection: {
            // Order of detection methods
            order: ['localStorage', 'navigator', 'htmlTag'],
            // Cache user language in localStorage
            caches: ['localStorage'],
            // localStorage key name
            lookupLocalStorage: 'echolive-language',
        },

        // React specific options
        react: {
            useSuspense: false, // Disable suspense for SSR compatibility
        },
    });

// Helper function to get current language info
export const getCurrentLanguage = () => {
    const currentCode = i18n.language || 'en';
    return SUPPORTED_LANGUAGES.find(lang => lang.code === currentCode) || SUPPORTED_LANGUAGES[0];
};

// Helper function to change language
export const changeLanguage = async (langCode) => {
    await i18n.changeLanguage(langCode);

    // Handle RTL languages
    const langInfo = SUPPORTED_LANGUAGES.find(lang => lang.code === langCode);
    if (langInfo?.rtl) {
        document.documentElement.setAttribute('dir', 'rtl');
    } else {
        document.documentElement.setAttribute('dir', 'ltr');
    }

    // Update HTML lang attribute
    document.documentElement.setAttribute('lang', langCode);

    return langInfo;
};

// Helper to get NLLB language code from i18n code
export const getNLLBCode = (i18nCode) => {
    const lang = SUPPORTED_LANGUAGES.find(l => l.code === i18nCode);
    return lang?.nllbCode || 'eng_Latn';
};

export default i18n;
