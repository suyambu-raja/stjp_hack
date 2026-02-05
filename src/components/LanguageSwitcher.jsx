/**
 * Language Switcher Component
 * ===========================
 * A beautiful dropdown component that allows users to switch 
 * between languages. The entire app UI will update when language changes.
 */

import React, { useState, useRef, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { Globe, ChevronDown, Check } from 'lucide-react';
import { SUPPORTED_LANGUAGES, changeLanguage, getCurrentLanguage } from '../i18n';

const LanguageSwitcher = ({ variant = 'dropdown', showLabel = true }) => {
    const { i18n } = useTranslation();
    const [isOpen, setIsOpen] = useState(false);
    const [currentLang, setCurrentLang] = useState(getCurrentLanguage());
    const dropdownRef = useRef(null);

    // Update current language when i18n language changes
    useEffect(() => {
        setCurrentLang(getCurrentLanguage());
    }, [i18n.language]);

    // Close dropdown when clicking outside
    useEffect(() => {
        const handleClickOutside = (event) => {
            if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
                setIsOpen(false);
            }
        };

        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    }, []);

    const handleLanguageChange = async (langCode) => {
        const newLang = await changeLanguage(langCode);
        setCurrentLang(newLang);
        setIsOpen(false);
    };

    // Compact button variant for navbar
    if (variant === 'compact') {
        return (
            <div className="relative" ref={dropdownRef}>
                <button
                    onClick={() => setIsOpen(!isOpen)}
                    className="flex items-center gap-2 px-3 py-2 rounded-lg bg-white/10 hover:bg-white/20 dark:bg-gray-800 dark:hover:bg-gray-700 transition-all border border-gray-200/20 dark:border-gray-700"
                    aria-label="Change language"
                >
                    <span className="text-lg">{currentLang.flag}</span>
                    <span className="text-sm font-medium text-gray-700 dark:text-gray-200 hidden sm:inline">
                        {currentLang.code.toUpperCase()}
                    </span>
                    <ChevronDown
                        size={14}
                        className={`text-gray-500 transition-transform duration-200 ${isOpen ? 'rotate-180' : ''}`}
                    />
                </button>

                {isOpen && (
                    <div className="absolute right-0 mt-2 w-56 bg-white dark:bg-gray-800 rounded-xl shadow-xl border border-gray-100 dark:border-gray-700 py-2 z-50 animate-fade-in max-h-80 overflow-y-auto">
                        {SUPPORTED_LANGUAGES.map((lang) => (
                            <button
                                key={lang.code}
                                onClick={() => handleLanguageChange(lang.code)}
                                className={`w-full flex items-center gap-3 px-4 py-2.5 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors ${currentLang.code === lang.code ? 'bg-green-50 dark:bg-green-900/20' : ''
                                    }`}
                            >
                                <span className="text-xl">{lang.flag}</span>
                                <div className="flex-1 text-left">
                                    <div className="text-sm font-medium text-gray-800 dark:text-white">
                                        {lang.nativeName}
                                    </div>
                                    <div className="text-xs text-gray-500 dark:text-gray-400">
                                        {lang.name}
                                    </div>
                                </div>
                                {currentLang.code === lang.code && (
                                    <Check size={16} className="text-green-500" />
                                )}
                            </button>
                        ))}
                    </div>
                )}
            </div>
        );
    }

    // Full dropdown variant for settings page
    return (
        <div className="relative" ref={dropdownRef}>
            <button
                onClick={() => setIsOpen(!isOpen)}
                className="w-full flex items-center justify-between gap-3 px-4 py-3 rounded-xl bg-gray-50 dark:bg-gray-700 border border-gray-200 dark:border-gray-600 hover:border-green-400 dark:hover:border-green-500 transition-all"
            >
                <div className="flex items-center gap-3">
                    <Globe size={20} className="text-green-500" />
                    <span className="text-xl">{currentLang.flag}</span>
                    <div className="text-left">
                        <div className="font-medium text-gray-800 dark:text-white">
                            {currentLang.nativeName}
                        </div>
                        {showLabel && (
                            <div className="text-xs text-gray-500 dark:text-gray-400">
                                {currentLang.name}
                            </div>
                        )}
                    </div>
                </div>
                <ChevronDown
                    size={20}
                    className={`text-gray-400 transition-transform duration-200 ${isOpen ? 'rotate-180' : ''}`}
                />
            </button>

            {isOpen && (
                <div className="absolute left-0 right-0 mt-2 bg-white dark:bg-gray-800 rounded-xl shadow-xl border border-gray-100 dark:border-gray-700 py-2 z-50 max-h-64 overflow-y-auto animate-fade-in">
                    {SUPPORTED_LANGUAGES.map((lang) => (
                        <button
                            key={lang.code}
                            onClick={() => handleLanguageChange(lang.code)}
                            className={`w-full flex items-center gap-3 px-4 py-3 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors ${currentLang.code === lang.code ? 'bg-green-50 dark:bg-green-900/20' : ''
                                }`}
                        >
                            <span className="text-xl">{lang.flag}</span>
                            <div className="flex-1 text-left">
                                <div className="font-medium text-gray-800 dark:text-white">
                                    {lang.nativeName}
                                </div>
                                <div className="text-xs text-gray-500 dark:text-gray-400">
                                    {lang.name}
                                </div>
                            </div>
                            {currentLang.code === lang.code && (
                                <Check size={18} className="text-green-500" />
                            )}
                        </button>
                    ))}
                </div>
            )}
        </div>
    );
};

export default LanguageSwitcher;
