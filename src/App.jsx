import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  User, Globe, Bell, Video, Headphones, Palette, Shield,
  Eraser, LogOut, Trash2, LayoutDashboard,
  Settings, CheckCircle, AlertCircle, X, Camera, Moon, Sun,
  Play, ChevronDown, UploadCloud, Youtube, Radio, FileVideo,
  ArrowRight, ArrowLeft, Loader2
} from 'lucide-react';
import { AnimatePresence } from 'framer-motion';
import { useTranslation } from 'react-i18next';
import Chatbot from './Chatbot';
import { authAPI, storage } from './api';
import LanguageSwitcher from './components/LanguageSwitcher';
import LiveTranslationPlayer from './components/LiveTranslationPlayer';
import { useAuth } from './firebase';

// --- Global Styles & Animations ---
const GlobalStyles = () => (
  <style>{`
    :root {
      --brand-primary: #2ecc71;
      --brand-light: #eafaf1;
      --brand-dark: #27ae60;
      --brand-bg: #f8fcf9;
    }
    
    .dark {
      --brand-light: #1f2937;
      --brand-bg: #111827;
      color-scheme: dark;
    }
    
    body {
      background-color: var(--brand-bg);
      color: #1f2937;
      font-family: 'Outfit', sans-serif;
      overflow-x: hidden;
      transition: background-color 0.3s, color 0.3s;
    }
    
    .dark body {
      color: #f3f4f6;
    }
    
    /* Custom Utility Classes mapped to Variables */
    .bg-brand-green { background-color: var(--brand-primary); }
    .text-brand-green { color: var(--brand-primary); }
    .border-brand-green { border-color: var(--brand-primary); }
    .bg-brand-light { background-color: var(--brand-light); }
    .bg-brand-bg { background-color: var(--brand-bg); }
    .hover\\:bg-brand-dark:hover { background-color: var(--brand-dark); }
    .hover\\:text-brand-green:hover { color: var(--brand-primary); }
    
    /* Animations */
    @keyframes float {
      0%, 100% { transform: translateY(0); }
      50% { transform: translateY(-10px); }
    }
    .animate-float { animation: float 6s ease-in-out infinite; }

    @keyframes pulse-glow {
      0%, 100% { box-shadow: 0 0 0 0 rgba(46, 204, 113, 0.4); }
      50% { box-shadow: 0 0 0 25px rgba(46, 204, 113, 0); }
    }
    .animate-pulse-glow { animation: pulse-glow 3s infinite; }

    @keyframes slide-up {
      0% { opacity: 0; transform: translateY(20px); }
      100% { opacity: 1; transform: translateY(0); }
    }
    .animate-slide-up { animation: slide-up 0.8s ease-out forwards; }

    @keyframes fade-in {
      0% { opacity: 0; }
      100% { opacity: 1; }
    }
    .animate-fade-in { animation: fade-in 0.5s ease-out forwards; }

    @keyframes slide-in-right {
      0% { transform: translateX(100%); opacity: 0; }
      100% { transform: translateX(0); opacity: 1; }
    }
    .animate-slide-in-right { animation: slide-in-right 0.3s ease-out forwards; }

    @keyframes scale-enter {
      0% { transform: scale(0.9); opacity: 0; }
      60% { transform: scale(1.1); opacity: 1; }
      100% { transform: scale(1); opacity: 1; }
    }
    .animate-scale-enter { animation: scale-enter 1.2s cubic-bezier(0.34, 1.56, 0.64, 1) forwards; }

    @keyframes ripple {
      0% { width: 100%; height: 100%; opacity: 0.8; border-width: 2px; }
      100% { width: 250%; height: 250%; opacity: 0; border-width: 0px; }
    }
    .ripple-ring {
      position: absolute;
      top: 50%;
      left: 50%;
      transform: translate(-50%, -50%);
      border: 2px solid var(--brand-primary);
      border-radius: 50%;
      animation: ripple 3s infinite cubic-bezier(0, 0.2, 0.8, 1);
    }
    .ripple-ring:nth-child(2) { animation-delay: 1s; }
    .ripple-ring:nth-child(3) { animation-delay: 2s; }

    /* Input Floating Label Animations - Using Tailwind Peer Selectors */
    .input-group { position: relative; }

    /* Glass Effects */
    .bg - gradient - animate {
  background: radial - gradient(circle at 50 % 50 %, rgba(234, 250, 241, 1) 0 %, rgba(255, 255, 255, 1) 70 %);
}
    .dark.bg - gradient - animate {
  background: radial - gradient(circle at 50 % 50 %, #1f2937 0 %, #111827 70 %);
}

    /* Toggle Switch */
    .toggle - checkbox:checked {
  right: 0;
  border - color: var(--brand - primary);
}
    .toggle - checkbox: checked + .toggle - label {
  background - color: var(--brand - primary);
}

    /* Scrollbar */
    .dashboard - scroll:: -webkit - scrollbar { width: 6px; }
    .dashboard - scroll:: -webkit - scrollbar - track { background: transparent; }
    .dashboard - scroll:: -webkit - scrollbar - thumb { background - color: #cbd5e1; border - radius: 20px; }
    .dark.dashboard - scroll:: -webkit - scrollbar - thumb { background - color: #4b5563; }
`}</style>
);

// --- Assets ---
const LOGO_URL = "https://pub-141831e61e69445289222976a15b6fb3.r2.dev/Image_to_url_V2/ECHOLIVE_LOGO_imgupscaler-ai_General_4K-removebg-p-imagetourl.cloud-1770269871223-klkg8o.png";
const CHATBOT_ICON = "https://pub-141831e61e69445289222976a15b6fb3.r2.dev/Image_to_url_V2/Gemini_Generated_Image_fvnagcfvnagcfvna-imagetourl.cloud-1770283690817-2m73dh.png";
const SUCCESS_LOTTIE = "https://lottie.host/bc59fddc-8f05-4a1e-94ee-aea1a40ff52d/RQCvuHhyrq.lottie";
const REGISTRATION_SUCCESS_LOTTIE = "https://lottie.host/362a8d8d-6d49-4caa-99ae-5483f050abf5/XWaK09aZLK.lottie";

// New Assets for Cards
const LIVE_STREAM_IMG = "https://pub-141831e61e69445289222976a15b6fb3.r2.dev/Image_to_url_V2/image-5-imagetourl.cloud-1770291136204-28plmx.jpg";
const YOUTUBE_IMG = "https://pub-141831e61e69445289222976a15b6fb3.r2.dev/Image_to_url_V2/image-6-imagetourl.cloud-1770291136256-80zwfq.jpg";
const VIDEO_UPLOAD_IMG = "https://pub-141831e61e69445289222976a15b6fb3.r2.dev/Image_to_url_V2/OIP-1-imagetourl.cloud-1770291136332-21p4go.jpg";

// ==========================================
// UI HELPER: TOAST NOTIFICATION
// ==========================================
const Toast = ({ message, type = 'success', onClose }) => {
  useEffect(() => {
    const timer = setTimeout(onClose, 3000);
    return () => clearTimeout(timer);
  }, [onClose]);

  const bgClass = type === 'success' ? 'bg-brand-green' : 'bg-red-500';
  const Icon = type === 'success' ? CheckCircle : AlertCircle;

  return (
    <div className="fixed top-24 right-6 z-50 animate-slide-in-right">
      <div className={`${bgClass} text - white px - 6 py - 4 rounded - xl shadow - lg flex items - center gap - 3 min - w - [300px]`}>
        <Icon size={24} />
        <div>
          <h4 className="font-bold text-sm uppercase tracking-wide">{type}</h4>
          <p className="text-sm opacity-90">{message}</p>
        </div>
        <button onClick={onClose} className="ml-auto text-white/80 hover:text-white">
          <X size={20} />
        </button>
      </div>
    </div>
  );
};

// ==========================================
// UI HELPER: TOGGLE SWITCH
// ==========================================
const ToggleSwitch = ({ id, checked, onChange, disabled }) => {
  return (
    <div className="relative inline-block w-12 mr-2 align-middle select-none transition duration-200 ease-in">
      <input
        type="checkbox"
        name={id}
        id={id}
        checked={checked}
        onChange={onChange}
        disabled={disabled}
        className="toggle-checkbox absolute block w-6 h-6 rounded-full bg-white border-4 appearance-none cursor-pointer disabled:opacity-50 transition-all duration-300"
        style={{
          right: checked ? '0' : '50%',
          borderColor: checked ? 'transparent' : '#e5e7eb'
        }}
      />
      <label
        htmlFor={id}
        className={`toggle - label block overflow - hidden h - 6 rounded - full cursor - pointer transition - colors duration - 300 ${checked ? 'bg-brand-green' : 'bg-gray-300 dark:bg-gray-600'} `}
      ></label>
    </div>
  );
};

// ==========================================
// COMPONENT: UPLOAD DASHBOARD & FLOWS
// ==========================================
const UploadDashboard = ({ onFlowStart }) => {
  const { t } = useTranslation();
  // --- State for Flow Management ---
  const [activeFlow, setActiveFlow] = useState(null); // 'stream', 'youtube', 'upload'
  const [step, setStep] = useState(0); // 0: dashboard, 1: input, 2: language, 3: playing
  const [inputValue, setInputValue] = useState("");
  const [selectedLanguage, setSelectedLanguage] = useState("");
  const [mediaFile, setMediaFile] = useState(null);

  // Navigation Handlers
  const handleCardClick = (type) => {
    setActiveFlow(type);
    setStep(1); // Go to first step page
  };

  const handleBack = () => {
    if (step === 1) {
      // Go back to main dashboard
      setActiveFlow(null);
      setStep(0);
      setInputValue("");
      setMediaFile(null);
    } else if (step > 1) {
      setStep(step - 1);
    }
  };

  const handleInputSubmit = () => {
    if (activeFlow === 'upload' && !mediaFile) return;
    if (activeFlow !== 'upload' && !inputValue) return;
    setStep(2); // Go to language selection
  };

  const handleLanguageSubmit = () => {
    if (!selectedLanguage) return;
    setStep(3); // Go to player
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setMediaFile(e.target.files[0]);
    }
  };

  const languages = [
    { name: "English", flag: "🇺🇸" },
    { name: "Spanish", flag: "🇪🇸" },
    { name: "French", flag: "🇫🇷" },
    { name: "German", flag: "🇩🇪" },
    { name: "Hindi", flag: "🇮🇳" },
    { name: "Chinese", flag: "🇨🇳" },
    { name: "Japanese", flag: "🇯🇵" },
    { name: "Arabic", flag: "🇸🇦" }
  ];

  // --- Render Functions for Each Step ---

  // STEP 0: Main Dashboard Grid
  const renderDashboardGrid = () => (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-8 animate-slide-up">
      {/* Card 1: Live Stream */}
      <div
        onClick={() => handleCardClick('stream')}
        className="bg-green-50 dark:bg-gray-800 rounded-3xl p-8 border-2 border-transparent hover:border-brand-green shadow-sm hover:shadow-xl hover:-translate-y-2 transition-all cursor-pointer group h-96 flex flex-col items-center justify-center text-center"
      >
        <div className="w-28 h-28 mb-8 rounded-full bg-white dark:bg-gray-700 shadow-md flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
          <img src={LIVE_STREAM_IMG} alt="Live Stream" className="w-20 h-20 object-contain rounded-full" />
        </div>
        <h3 className="text-2xl font-bold text-gray-800 dark:text-white mb-3">{t('dashboard.liveStream')}</h3>
        <p className="text-gray-500 dark:text-gray-400 text-sm px-4">{t('dashboard.liveStreamDesc')}</p>
        <button className="mt-8 px-6 py-2 rounded-full bg-white dark:bg-gray-700 text-brand-green font-bold shadow-sm group-hover:bg-brand-green group-hover:text-white transition-all">
          {t('common.startNow')}
        </button>
      </div>

      {/* Card 2: YouTube */}
      <div
        onClick={() => handleCardClick('youtube')}
        className="bg-green-50 dark:bg-gray-800 rounded-3xl p-8 border-2 border-transparent hover:border-red-500 shadow-sm hover:shadow-xl hover:-translate-y-2 transition-all cursor-pointer group h-96 flex flex-col items-center justify-center text-center"
      >
        <div className="w-28 h-28 mb-8 rounded-full bg-white dark:bg-gray-700 shadow-md flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
          <img src={YOUTUBE_IMG} alt="YouTube" className="w-20 h-20 object-contain rounded-full" />
        </div>
        <h3 className="text-2xl font-bold text-gray-800 dark:text-white mb-3">{t('dashboard.youtubeVideo')}</h3>
        <p className="text-gray-500 dark:text-gray-400 text-sm px-4">{t('dashboard.youtubeDesc')}</p>
        <button className="mt-8 px-6 py-2 rounded-full bg-white dark:bg-gray-700 text-red-500 font-bold shadow-sm group-hover:bg-red-500 group-hover:text-white transition-all">
          {t('common.startNow')}
        </button>
      </div>

      {/* Card 3: Upload */}
      <div
        onClick={() => handleCardClick('upload')}
        className="bg-green-50 dark:bg-gray-800 rounded-3xl p-8 border-2 border-transparent hover:border-blue-500 shadow-sm hover:shadow-xl hover:-translate-y-2 transition-all cursor-pointer group h-96 flex flex-col items-center justify-center text-center"
      >
        <div className="w-28 h-28 mb-8 rounded-full bg-white dark:bg-gray-700 shadow-md flex items-center justify-center group-hover:scale-110 transition-transform duration-300">
          <img src={VIDEO_UPLOAD_IMG} alt="Upload" className="w-20 h-20 object-contain rounded-full" />
        </div>
        <h3 className="text-2xl font-bold text-gray-800 dark:text-white mb-3">{t('dashboard.uploadVideo')}</h3>
        <p className="text-gray-500 dark:text-gray-400 text-sm px-4">{t('dashboard.uploadDesc')}</p>
        <button className="mt-8 px-6 py-2 rounded-full bg-white dark:bg-gray-700 text-blue-500 font-bold shadow-sm group-hover:bg-blue-500 group-hover:text-white transition-all">
          {t('common.startNow')}
        </button>
      </div>
    </div>
  );

  // STEP 1: Input Page
  const renderInputPage = () => {
    const isUpload = activeFlow === 'upload';
    const title = activeFlow === 'stream' ? t('flow.pasteStreamLink') : activeFlow === 'youtube' ? t('flow.pasteYoutubeLink') : t('flow.uploadYourVideo');
    const placeholder = activeFlow === 'stream' ? "https://stream-link..." : "https://youtube.com/watch?...";
    const Icon = activeFlow === 'stream' ? Radio : activeFlow === 'youtube' ? Youtube : UploadCloud;

    return (
      <div className="w-full h-full flex flex-col items-center justify-center animate-fade-in py-10">
        <div className="w-full max-w-2xl bg-white dark:bg-gray-800 rounded-3xl shadow-xl p-10 border border-gray-100 dark:border-gray-700">
          {/* Header */}
          <div className="flex items-center mb-8">
            <button onClick={handleBack} className="p-2 rounded-full hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors mr-4">
              <ArrowLeft size={24} className="text-gray-600 dark:text-gray-300" />
            </button>
            <h2 className="text-3xl font-bold text-gray-800 dark:text-white flex items-center">
              <Icon size={32} className="mr-3 text-brand-green" />
              {title}
            </h2>
          </div>

          {/* Content */}
          <div className="mb-8">
            {isUpload ? (
              <label className="flex flex-col items-center justify-center w-full h-64 border-2 border-gray-300 border-dashed rounded-2xl cursor-pointer bg-gray-50 dark:hover:bg-gray-800 dark:bg-gray-700 hover:bg-gray-100 dark:border-gray-600 dark:hover:border-gray-500 transition-all">
                <div className="flex flex-col items-center justify-center pt-5 pb-6">
                  {mediaFile ? (
                    <>
                      <FileVideo size={64} className="text-brand-green mb-4" />
                      <p className="mb-2 text-lg font-semibold text-gray-700 dark:text-gray-300">{mediaFile.name}</p>
                      <p className="text-sm text-gray-500">{(mediaFile.size / (1024 * 1024)).toFixed(2)} MB</p>
                    </>
                  ) : (
                    <>
                      <UploadCloud size={64} className="text-gray-400 mb-4" />
                      <p className="mb-2 text-lg text-gray-500 dark:text-gray-400"><span className="font-semibold">{t('flow.clickToUpload')}</span> {t('flow.orDragDrop')}</p>
                      <p className="text-xs text-gray-500 dark:text-gray-400">{t('flow.maxFileSize')}</p>
                    </>
                  )}
                </div>
                <input type="file" className="hidden" accept="video/*" onChange={handleFileChange} />
              </label>
            ) : (
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">{t('flow.videoUrl')}</label>
                <input
                  type="text"
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  placeholder={placeholder}
                  className="w-full px-6 py-4 rounded-xl bg-gray-50 dark:bg-gray-700 border border-gray-200 dark:border-gray-600 focus:border-brand-green focus:ring-4 focus:ring-brand-green/10 outline-none text-xl dark:text-white transition-all placeholder-gray-400"
                  autoFocus
                />
              </div>
            )}
          </div>

          {/* Action */}
          <button
            onClick={handleInputSubmit}
            disabled={isUpload ? !mediaFile : !inputValue}
            className="w-full py-4 bg-brand-green hover:bg-brand-dark text-white text-lg rounded-xl font-bold shadow-lg shadow-brand-green/30 transform transition-all active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
          >
            {t('common.continue')} <ArrowRight size={24} className="ml-2" />
          </button>
        </div>
      </div>
    );
  };

  // STEP 2: Language Page
  const renderLanguagePage = () => {
    return (
      <div className="w-full h-full flex flex-col items-center justify-center animate-slide-in-right py-10">
        <div className="w-full max-w-3xl bg-white dark:bg-gray-800 rounded-3xl shadow-xl p-10 border border-gray-100 dark:border-gray-700">
          {/* Header */}
          <div className="flex items-center mb-8">
            <button onClick={handleBack} className="p-2 rounded-full hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors mr-4">
              <ArrowLeft size={24} className="text-gray-600 dark:text-gray-300" />
            </button>
            <h2 className="text-3xl font-bold text-gray-800 dark:text-white">{t('flow.chooseLanguage')}</h2>
          </div>

          <p className="text-gray-500 dark:text-gray-400 mb-6 text-lg">{t('flow.selectLanguageDesc')}</p>

          {/* Language Grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-10">
            {languages.map((lang) => (
              <button
                key={lang.name}
                onClick={() => setSelectedLanguage(lang.name)}
                className={`p - 6 rounded - 2xl border - 2 flex flex - col items - center justify - center transition - all ${selectedLanguage === lang.name
                  ? 'border-brand-green bg-brand-light dark:bg-brand-green/20 scale-105 shadow-md'
                  : 'border-gray-100 dark:border-gray-700 hover:border-brand-green hover:shadow-sm bg-gray-50 dark:bg-gray-700/50'
                  } `}
              >
                <span className="text-4xl mb-2">{lang.flag}</span>
                <span className={`font - bold ${selectedLanguage === lang.name ? 'text-brand-dark dark:text-brand-green' : 'text-gray-700 dark:text-gray-300'} `}>
                  {lang.name}
                </span>
              </button>
            ))}
          </div>

          {/* Action */}
          <button
            onClick={handleLanguageSubmit}
            disabled={!selectedLanguage}
            className="w-full py-4 bg-brand-green hover:bg-brand-dark text-white text-lg rounded-xl font-bold shadow-lg shadow-brand-green/30 transform transition-all active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
          >
            {t('flow.startProcessing')} <Play size={24} className="ml-2 fill-current" />
          </button>
        </div>
      </div>
    );
  };

  // STEP 3: Player Page
  const renderPlayerPage = () => {
    let sourceUrl = inputValue;
    if (activeFlow === 'upload' && mediaFile) {
      sourceUrl = URL.createObjectURL(mediaFile);
    } else if (activeFlow === 'youtube') {
      // Extract video ID from various YouTube URL formats
      let videoId = '';
      const url = inputValue.trim();

      // Handle different YouTube URL formats:
      // 1. https://www.youtube.com/watch?v=VIDEO_ID
      // 2. https://youtu.be/VIDEO_ID
      // 3. https://www.youtube.com/embed/VIDEO_ID
      // 4. https://www.youtube.com/v/VIDEO_ID
      // 5. https://www.youtube.com/shorts/VIDEO_ID

      const watchMatch = url.match(/[?&]v=([a-zA-Z0-9_-]{11})/);
      const shortMatch = url.match(/youtu\.be\/([a-zA-Z0-9_-]{11})/);
      const embedMatch = url.match(/embed\/([a-zA-Z0-9_-]{11})/);
      const vMatch = url.match(/\/v\/([a-zA-Z0-9_-]{11})/);
      const shortsMatch = url.match(/shorts\/([a-zA-Z0-9_-]{11})/);

      if (watchMatch) {
        videoId = watchMatch[1];
      } else if (shortMatch) {
        videoId = shortMatch[1];
      } else if (embedMatch) {
        videoId = embedMatch[1];
      } else if (vMatch) {
        videoId = vMatch[1];
      } else if (shortsMatch) {
        videoId = shortsMatch[1];
      }

      if (videoId) {
        sourceUrl = `https://www.youtube.com/embed/${videoId}?autoplay=1`;
      } else {
        // If no valid video ID found, show an error state
        sourceUrl = '';
      }
    }

    return (
      <div className="w-full h-[80vh] bg-black rounded-3xl overflow-hidden shadow-2xl animate-fade-in relative flex flex-col">
        {/* Player Header inside the card */}
        <div className="bg-gray-900 text-white p-4 flex items-center justify-between z-10">
          <button onClick={() => setStep(0)} className="flex items-center text-gray-300 hover:text-white transition-colors">
            <ArrowLeft size={20} className="mr-2" /> {t('flow.backToDashboard')}
          </button>
          <div className="flex items-center space-x-2">
            <span className="bg-brand-green px-3 py-1 rounded-full text-xs font-bold text-white uppercase tracking-wider">
              {t('flow.translationActive')}
            </span>
          </div>
        </div>

        {/* Video Area */}
        <div className="flex-1 flex items-center justify-center bg-black relative">
          {activeFlow === 'youtube' ? (
            sourceUrl ? (
              <iframe
                src={sourceUrl}
                title="YouTube video player"
                className="w-full h-full border-0"
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                allowFullScreen
              ></iframe>
            ) : (
              <div className="text-center text-white p-8">
                <div className="text-6xl mb-4">⚠️</div>
                <h3 className="text-2xl font-bold mb-2">{t('flow.invalidUrl') || 'Invalid YouTube URL'}</h3>
                <p className="text-gray-400">{t('flow.invalidUrlDesc') || 'Please enter a valid YouTube video link'}</p>
                <button
                  onClick={handleBack}
                  className="mt-6 px-6 py-2 bg-brand-green hover:bg-brand-dark text-white rounded-xl font-medium transition-colors"
                >
                  {t('flow.tryAgain') || 'Try Again'}
                </button>
              </div>
            )
          ) : (
            <video src={sourceUrl} controls autoPlay className="w-full h-full max-h-full object-contain" />
          )}

          {/* Caption Overlay for YouTube - Note about limitation */}
          {activeFlow === 'youtube' && sourceUrl && (
            <div className="absolute bottom-10 left-1/2 transform -translate-x-1/2 bg-black/80 backdrop-blur-md text-white px-6 py-3 rounded-xl text-center border border-white/10">
              <p className="text-sm text-yellow-300 mb-1">⚠️ {t('player.youtubeCaptionNote') || 'YouTube: Audio translation not available'}</p>
              <p className="text-xs text-gray-400">{t('flow.uploadVideoForTranslation') || 'Upload a video file for full audio translation'}</p>
            </div>
          )}

          {/* Status for stream/other flows */}
          {activeFlow !== 'youtube' && (
            <div className="absolute bottom-10 left-1/2 transform -translate-x-1/2 bg-black/70 backdrop-blur-md text-white px-6 py-3 rounded-full text-lg animate-pulse border border-white/10">
              <span className="flex items-center">
                <div className="w-2 h-2 bg-green-500 rounded-full mr-3 animate-pulse"></div>
                {t('flow.generatingCaptions', { language: selectedLanguage })}
              </span>
            </div>
          )}
        </div>
      </div>
    );
  };

  // --- Main Render Decision ---
  // Use LiveTranslationPlayer for uploaded videos
  if (step === 3 && activeFlow === 'upload' && mediaFile) {
    return (
      <LiveTranslationPlayer
        videoSource={URL.createObjectURL(mediaFile)}
        sourceLanguage="English"
        targetLanguage={selectedLanguage}
        onBack={() => { setStep(0); setActiveFlow(null); setMediaFile(null); }}
        isUploadedFile={true}
      />
    );
  }

  // Use regular player for YouTube and stream (with caption-only note)
  if (step === 3) return renderPlayerPage();

  return (
    <div className="w-full h-full">
      {step === 0 && renderDashboardGrid()}
      {step === 1 && renderInputPage()}
      {step === 2 && renderLanguagePage()}
    </div>
  );
};

// ==========================================
// COMPONENT: SETTINGS VIEW
// ==========================================
const SettingsView = ({ settings, updateSettings, showToast, onLogout }) => {
  const { t } = useTranslation();
  const [profileForm, setProfileForm] = useState(settings.profile);
  const [passwordForm, setPasswordForm] = useState({ old: '', new: '', confirm: '' });
  const [showPassword, setShowPassword] = useState(false);
  const [hasProfileChanges, setHasProfileChanges] = useState(false);

  const handleProfileChange = (e) => {
    const { name, value } = e.target;
    const newForm = { ...profileForm, [name]: value };
    setProfileForm(newForm);
    setHasProfileChanges(JSON.stringify(newForm) !== JSON.stringify(settings.profile));
  };

  const saveProfile = () => {
    if (profileForm.mobile.replace(/\D/g, '').length !== 10) {
      showToast("Mobile number must be 10 digits", "error");
      return;
    }
    updateSettings('profile', profileForm);
    setHasProfileChanges(false);
    showToast("Profile updated successfully");
  };

  const toggleSetting = (section, key) => {
    const newSection = { ...settings[section], [key]: !settings[section][key] };
    updateSettings(section, newSection);
  };

  const selectSetting = (section, key, value) => {
    const newSection = { ...settings[section], [key]: value };
    updateSettings(section, newSection);
  };

  const handlePasswordChange = (e) => {
    setPasswordForm({ ...passwordForm, [e.target.name]: e.target.value });
  };

  const savePassword = () => {
    if (!passwordForm.old || !passwordForm.new) {
      showToast("Please fill in all password fields", "error");
      return;
    }
    if (passwordForm.new !== passwordForm.confirm) {
      showToast("New passwords do not match", "error");
      return;
    }
    setTimeout(() => {
      setPasswordForm({ old: '', new: '', confirm: '' });
      showToast("Password changed successfully");
    }, 500);
  };

  const handleThemeMode = () => {
    const newMode = settings.theme.mode === 'light' ? 'dark' : 'light';
    updateSettings('theme', { ...settings.theme, mode: newMode });
  };

  const handleAccentColor = (color) => {
    updateSettings('theme', { ...settings.theme, accentColor: color });
  };

  const clearHistory = () => {
    if (window.confirm("Are you sure you want to clear your viewing history?")) {
      showToast("History cleared");
    }
  };

  const deleteAccount = () => {
    if (window.confirm("WARNING: This will permanently delete your account. This action cannot be undone. Proceed?")) {
      onLogout();
      alert("Account deleted.");
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-8 animate-fade-in pb-20">
      <h2 className="text-3xl font-bold text-gray-800 dark:text-white mb-6">{t('settings.title')}</h2>

      {/* Profile */}
      <div className="bg-white dark:bg-gray-800 rounded-2xl p-6 shadow-sm border border-gray-100 dark:border-gray-700">
        <div className="flex items-center mb-6">
          <div className="w-10 h-10 rounded-full bg-blue-100 dark:bg-blue-900 text-blue-500 flex items-center justify-center mr-3">
            <User size={20} />
          </div>
          <h3 className="text-xl font-bold text-gray-800 dark:text-white">{t('settings.profile.title')}</h3>
        </div>

        <div className="grid md:grid-cols-3 gap-8">
          <div className="flex flex-col items-center justify-center space-y-4">
            <div className="relative w-32 h-32 rounded-full overflow-hidden border-4 border-gray-100 dark:border-gray-700 group">
              <img src={settings.profile.avatar || "https://api.dicebear.com/7.x/avataaars/svg?seed=Felix"} alt="Avatar" className="w-full h-full object-cover" />
              <div className="absolute inset-0 bg-black/40 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity cursor-pointer">
                <Camera className="text-white" size={24} />
              </div>
            </div>
            <span className="text-xs text-gray-400">{t('settings.profile.clickToUpload')}</span>
          </div>

          <div className="md:col-span-2 space-y-4">
            <div className="grid md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-gray-500 uppercase mb-1">{t('settings.profile.fullName')}</label>
                <input type="text" name="name" value={profileForm.name} onChange={handleProfileChange} className="w-full px-4 py-2 rounded-lg bg-gray-50 dark:bg-gray-700 border border-gray-200 dark:border-gray-600 focus:border-brand-green outline-none dark:text-white transition-colors" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-500 uppercase mb-1">{t('settings.profile.mobile')}</label>
                <input type="text" name="mobile" value={profileForm.mobile} onChange={handleProfileChange} className="w-full px-4 py-2 rounded-lg bg-gray-50 dark:bg-gray-700 border border-gray-200 dark:border-gray-600 focus:border-brand-green outline-none dark:text-white transition-colors" />
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-500 uppercase mb-1">{t('settings.profile.email')}</label>
              <input type="email" value={profileForm.email} readOnly className="w-full px-4 py-2 rounded-lg bg-gray-100 dark:bg-gray-900 border border-gray-200 dark:border-gray-600 text-gray-500 cursor-not-allowed" />
            </div>
            <div className="flex justify-end pt-2">
              <button
                onClick={saveProfile}
                disabled={!hasProfileChanges}
                className={`px-6 py-2 rounded-lg font-medium transition-all ${hasProfileChanges ? 'bg-brand-green text-white hover:bg-brand-dark shadow-md' : 'bg-gray-200 dark:bg-gray-700 text-gray-400 cursor-not-allowed'}`}
              >
                {t('settings.profile.saveChanges')}
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Language */}
      <div className="bg-white dark:bg-gray-800 rounded-2xl p-6 shadow-sm border border-gray-100 dark:border-gray-700">
        <div className="flex items-center mb-6">
          <div className="w-10 h-10 rounded-full bg-indigo-100 dark:bg-indigo-900 text-indigo-500 flex items-center justify-center mr-3">
            <Globe size={20} />
          </div>
          <h3 className="text-xl font-bold text-gray-800 dark:text-white">{t('settings.language.title')}</h3>
        </div>
        <div className="flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="text-sm text-gray-500 dark:text-gray-400">{t('settings.language.description')}</div>
          <div className="w-full md:w-64">
            <LanguageSwitcher variant="dropdown" showLabel={false} />
          </div>
        </div>
      </div>

      {/* Notifications */}
      <div className="bg-white dark:bg-gray-800 rounded-2xl p-6 shadow-sm border border-gray-100 dark:border-gray-700">
        <div className="flex items-center mb-6">
          <div className="w-10 h-10 rounded-full bg-yellow-100 dark:bg-yellow-900 text-yellow-500 flex items-center justify-center mr-3">
            <Bell size={20} />
          </div>
          <h3 className="text-xl font-bold text-gray-800 dark:text-white">{t('settings.notifications.title')}</h3>
        </div>
        <div className="space-y-4">
          {[
            { key: 'email', label: t('settings.notifications.email'), desc: t('settings.notifications.emailDesc') },
            { key: 'stream', label: t('settings.notifications.stream'), desc: t('settings.notifications.streamDesc') },
            { key: 'community', label: t('settings.notifications.community'), desc: t('settings.notifications.communityDesc') },
            { key: 'processing', label: t('settings.notifications.processing'), desc: t('settings.notifications.processingDesc') },
          ].map((item) => (
            <div key={item.key} className="flex items-center justify-between py-2 border-b border-gray-50 dark:border-gray-700 last:border-0">
              <div>
                <h4 className="font-medium text-gray-800 dark:text-white">{item.label}</h4>
                <p className="text-xs text-gray-400">{item.desc}</p>
              </div>
              <ToggleSwitch
                id={`notif-${item.key}`}
                checked={settings.notifications[item.key]}
                onChange={() => toggleSetting('notifications', item.key)}
              />
            </div>
          ))}
        </div>
      </div>

      {/* Stream & Audio */}
      <div className="grid md:grid-cols-2 gap-8">
        <div className="bg-white dark:bg-gray-800 rounded-2xl p-6 shadow-sm border border-gray-100 dark:border-gray-700">
          <div className="flex items-center mb-6">
            <div className="w-10 h-10 rounded-full bg-purple-100 dark:bg-purple-900 text-purple-500 flex items-center justify-center mr-3">
              <Video size={20} />
            </div>
            <h3 className="text-lg font-bold text-gray-800 dark:text-white">{t('settings.stream.title')}</h3>
          </div>
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium dark:text-gray-300">{t('settings.stream.autoCamera')}</span>
              <ToggleSwitch id="stream-camera" checked={settings.stream.autoCamera} onChange={() => toggleSetting('stream', 'autoCamera')} />
            </div>
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium dark:text-gray-300">{t('settings.stream.autoCaptions')}</span>
              <ToggleSwitch id="stream-captions" checked={settings.stream.autoCaption} onChange={() => toggleSetting('stream', 'autoCaption')} />
            </div>
          </div>
        </div>

        <div className="bg-white dark:bg-gray-800 rounded-2xl p-6 shadow-sm border border-gray-100 dark:border-gray-700">
          <div className="flex items-center mb-6">
            <div className="w-10 h-10 rounded-full bg-pink-100 dark:bg-pink-900 text-pink-500 flex items-center justify-center mr-3">
              <Headphones size={20} />
            </div>
            <h3 className="text-lg font-bold text-gray-800 dark:text-white">{t('settings.audio.title')}</h3>
          </div>
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium dark:text-gray-300">{t('settings.audio.noiseReduction')}</span>
              <ToggleSwitch id="audio-noise" checked={settings.audio.noiseReduction} onChange={() => toggleSetting('audio', 'noiseReduction')} />
            </div>
            <div className="flex items-center justify-between gap-4">
              <span className="text-sm font-medium dark:text-gray-300">{t('settings.audio.captionSize')}</span>
              <select
                value={settings.audio.fontSize}
                onChange={(e) => selectSetting('audio', 'fontSize', e.target.value)}
                className="text-sm px-2 py-1 rounded bg-gray-50 dark:bg-gray-700 border border-gray-200 dark:border-gray-600 outline-none dark:text-white"
              >
                <option>{t('settings.audio.small')}</option>
                <option>{t('settings.audio.medium')}</option>
                <option>{t('settings.audio.large')}</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      {/* Theme */}
      <div className="bg-white dark:bg-gray-800 rounded-2xl p-6 shadow-sm border border-gray-100 dark:border-gray-700">
        <div className="flex items-center mb-6">
          <div className="w-10 h-10 rounded-full bg-teal-100 dark:bg-teal-900 text-teal-500 flex items-center justify-center mr-3">
            <Palette size={20} />
          </div>
          <h3 className="text-xl font-bold text-gray-800 dark:text-white">{t('settings.appearance.title')}</h3>
        </div>
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h4 className="font-medium text-gray-800 dark:text-white">{t('settings.appearance.darkMode')}</h4>
              <p className="text-xs text-gray-400">{t('settings.appearance.darkModeDesc')}</p>
            </div>
            <button
              onClick={handleThemeMode}
              className={`relative inline-flex h-8 w-16 items-center rounded-full transition-colors ${settings.theme.mode === 'dark' ? 'bg-indigo-500' : 'bg-gray-200'}`}
            >
              <span className={`inline-block h-6 w-6 transform rounded-full bg-white transition-transform ${settings.theme.mode === 'dark' ? 'translate-x-9' : 'translate-x-1'}`}>
                {settings.theme.mode === 'dark' ? (
                  <Moon size={12} className="text-indigo-500 absolute top-1.5 left-1.5" />
                ) : (
                  <Sun size={12} className="text-yellow-500 absolute top-1.5 left-1.5" />
                )}
              </span>
            </button>
          </div>

          <div>
            <h4 className="font-medium text-gray-800 dark:text-white mb-3">{t('settings.appearance.accentColor')}</h4>
            <div className="flex gap-3">
              {['#2ecc71', '#3b82f6', '#8b5cf6', '#ec4899', '#f59e0b'].map(color => (
                <button
                  key={color}
                  onClick={() => handleAccentColor(color)}
                  className={`w-8 h-8 rounded-full border-2 ${settings.theme.accentColor === color ? 'border-gray-400 scale-110' : 'border-transparent'}`}
                  style={{ backgroundColor: color }}
                ></button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Privacy */}
      <div className="bg-white dark:bg-gray-800 rounded-2xl p-6 shadow-sm border border-gray-100 dark:border-gray-700">
        <div className="flex items-center mb-6">
          <div className="w-10 h-10 rounded-full bg-red-100 dark:bg-red-900 text-red-500 flex items-center justify-center mr-3">
            <Shield size={20} />
          </div>
          <h3 className="text-xl font-bold text-gray-800 dark:text-white">{t('settings.privacy.title')}</h3>
        </div>

        <div className="max-w-md space-y-4">
          <h4 className="font-medium text-sm uppercase text-gray-500">{t('settings.privacy.changePassword')}</h4>
          <input
            type={showPassword ? "text" : "password"}
            name="old"
            placeholder={t('settings.privacy.currentPassword')}
            value={passwordForm.old}
            onChange={handlePasswordChange}
            className="w-full px-4 py-2 rounded-lg bg-gray-50 dark:bg-gray-700 border border-gray-200 dark:border-gray-600 focus:border-brand-green outline-none dark:text-white"
          />
          <div className="grid grid-cols-2 gap-4">
            <input
              type={showPassword ? "text" : "password"}
              name="new"
              placeholder={t('settings.privacy.newPassword')}
              value={passwordForm.new}
              onChange={handlePasswordChange}
              className="w-full px-4 py-2 rounded-lg bg-gray-50 dark:bg-gray-700 border border-gray-200 dark:border-gray-600 focus:border-brand-green outline-none dark:text-white"
            />
            <input
              type={showPassword ? "text" : "password"}
              name="confirm"
              placeholder={t('settings.privacy.confirmPassword')}
              value={passwordForm.confirm}
              onChange={handlePasswordChange}
              className="w-full px-4 py-2 rounded-lg bg-gray-50 dark:bg-gray-700 border border-gray-200 dark:border-gray-600 focus:border-brand-green outline-none dark:text-white"
            />
          </div>
          <div className="flex items-center justify-between">
            <label className="flex items-center text-sm text-gray-500 cursor-pointer">
              <input type="checkbox" checked={showPassword} onChange={() => setShowPassword(!showPassword)} className="mr-2" />
              {t('settings.privacy.showPassword')}
            </label>
            <button onClick={savePassword} className="px-4 py-2 bg-gray-800 dark:bg-gray-600 text-white rounded-lg text-sm hover:bg-black transition-colors">{t('settings.privacy.updatePassword')}</button>
          </div>
        </div>
      </div>

      {/* Account Actions */}
      <div className="border-t border-gray-200 dark:border-gray-700 pt-8 mt-8">
        <h3 className="text-lg font-bold text-red-500 mb-4">{t('settings.data.title')}</h3>
        <div className="flex flex-wrap gap-4">
          <button onClick={clearHistory} className="px-5 py-2.5 rounded-xl bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-600 text-gray-600 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors flex items-center">
            <Eraser className="mr-2" size={16} />
            {t('settings.data.clearHistory')}
          </button>
          <button onClick={onLogout} className="px-5 py-2.5 rounded-xl bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-600 text-gray-600 dark:text-gray-300 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors flex items-center">
            <LogOut className="mr-2" size={16} />
            {t('common.logout')}
          </button>
          <button onClick={deleteAccount} className="px-5 py-2.5 rounded-xl bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 text-red-600 dark:text-red-400 hover:bg-red-100 dark:hover:bg-red-900/40 transition-colors ml-auto flex items-center">
            <Trash2 className="mr-2" size={16} />
            {t('settings.data.deleteAccount')}
          </button>
        </div>
      </div>
    </div>
  );
};

// ==========================================
// COMPONENT: SPLASH SCREEN
// ==========================================
const SplashScreen = ({ onComplete }) => {
  useEffect(() => {
    const timer = setTimeout(() => {
      onComplete();
    }, 3500);
    return () => clearTimeout(timer);
  }, [onComplete]);

  return (
    <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-white/90 backdrop-blur-sm transition-opacity duration-1000">
      <div className="relative w-60 h-60 mb-10 flex items-center justify-center animate-float animate-scale-enter">
        <div className="ripple-ring w-48 h-48"></div>
        <div className="ripple-ring w-48 h-48"></div>
        <div className="ripple-ring w-48 h-48"></div>
        <div className="relative z-10 w-48 h-48 bg-white rounded-full shadow-2xl flex items-center justify-center animate-pulse-glow">
          <img src={LOGO_URL} alt="EchoLive Logo" className="w-32 h-32 object-contain animate-fade-in" />
        </div>
      </div>
      <div className="text-center overflow-hidden">
        <h1 className="text-5xl md:text-6xl font-bold tracking-tight mb-3 animate-slide-up" style={{ animationDelay: '0.2s' }}>
          <span className="text-gray-800">Echo</span><span className="text-brand-green">Live</span>
        </h1>
        <p className="text-gray-500 font-bold tracking-[0.25em] text-xs md:text-sm uppercase animate-slide-up opacity-0" style={{ animationDelay: '0.5s' }}>
          HEAR <span className="text-brand-green mx-1">•</span> CONNECT <span className="text-brand-green mx-1">•</span> LIVE
        </p>
      </div>
    </div>
  );
};

// ==========================================
// COMPONENT: LOGIN SCREEN
// ==========================================
const LoginScreen = ({ onLoginSuccess, onSwitchToSignup }) => {
  const { t } = useTranslation();
  const { signInWithGoogle } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isGoogleLoading, setIsGoogleLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email || !password) return;

    setIsLoading(true);
    setError("");

    try {
      await authAPI.login(email, password);
      onLoginSuccess();
    } catch (err) {
      setError(err.message || "Login failed. Please check your credentials.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleGoogleSignIn = async () => {
    setIsGoogleLoading(true);
    setError("");

    try {
      const result = await signInWithGoogle();
      if (result.success) {
        onLoginSuccess();
      } else {
        setError(result.error || "Google sign-in failed. Please try again.");
      }
    } catch (err) {
      setError(err.message || "Google sign-in failed. Please try again.");
    } finally {
      setIsGoogleLoading(false);
    }
  };

  return (
    <section className="relative z-10 w-full min-h-screen flex items-center justify-center p-4 animate-fade-in">
      <div className="glass-card w-full max-w-md rounded-2xl p-8 md:p-10 border border-white/50 dark:border-gray-700">
        <div className="text-center mb-8">
          <img src={LOGO_URL} alt="EchoLive Logo" className="w-16 h-16 mx-auto mb-4 object-contain" />
          <h2 className="text-2xl font-bold text-gray-800 dark:text-white">{t('auth.loginTitle')}</h2>
          <p className="text-gray-500 dark:text-gray-400 text-sm mt-1">{t('auth.loginSubtitle')}</p>
        </div>

        {error && (
          <div className="mb-4 p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg text-red-600 dark:text-red-400 text-sm flex items-center">
            <AlertCircle size={16} className="mr-2 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form className="space-y-6" onSubmit={handleSubmit}>
          <div className="space-y-2">
            <label htmlFor="login-email" className="block text-sm font-medium text-gray-700 dark:text-gray-300">{t('auth.email')}</label>
            <input
              type="email"
              id="login-email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-4 py-3 rounded-lg border border-gray-200 dark:border-gray-600 focus:border-brand-green focus:ring-2 focus:ring-brand-green/20 outline-none transition-all bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              placeholder="Enter your email"
              disabled={isLoading || isGoogleLoading}
              required
            />
          </div>
          <div className="space-y-2">
            <label htmlFor="login-password" className="block text-sm font-medium text-gray-700 dark:text-gray-300">{t('auth.password')}</label>
            <input
              type="password"
              id="login-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-4 py-3 rounded-lg border border-gray-200 dark:border-gray-600 focus:border-brand-green focus:ring-2 focus:ring-brand-green/20 outline-none transition-all bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
              placeholder="Enter your password"
              disabled={isLoading || isGoogleLoading}
              required
            />
          </div>
          <div className="flex items-center justify-between text-sm">
            <label className="flex items-center text-gray-500 dark:text-gray-400 cursor-pointer hover:text-gray-700 dark:hover:text-gray-300">
              <input type="checkbox" className="mr-2 rounded border-gray-300 dark:border-gray-600 text-brand-green focus:ring-brand-green" />
              {t('auth.rememberMe') || 'Remember me'}
            </label>
            <button type="button" className="text-brand-green hover:text-brand-dark dark:hover:text-brand-light font-medium transition-colors">{t('auth.forgotPassword') || 'Forgot Password?'}</button>
          </div>
          <button
            type="submit"
            disabled={isLoading || isGoogleLoading}
            className="w-full py-3.5 bg-brand-green hover:bg-brand-dark text-white rounded-lg font-semibold shadow-lg shadow-brand-green/30 transform transition-all duration-200 hover:-translate-y-0.5 active:translate-y-0 text-sm tracking-wide disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
          >
            {isLoading ? (
              <><Loader2 size={20} className="animate-spin mr-2" /> {t('common.loading')}</>
            ) : (
              t('auth.signIn')
            )}
          </button>
        </form>
        <div className="relative my-6">
          <div className="absolute inset-0 flex items-center"><div className="w-full border-t border-gray-200 dark:border-gray-600"></div></div>
          <div className="relative flex justify-center text-xs uppercase"><span className="bg-white dark:bg-gray-800 px-3 text-gray-400 dark:text-gray-500">{t('auth.orContinueWith')}</span></div>
        </div>
        <button
          type="button"
          onClick={handleGoogleSignIn}
          disabled={isLoading || isGoogleLoading}
          className="w-full flex items-center justify-center px-4 py-3 border border-gray-200 dark:border-gray-600 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-700 hover:border-gray-300 dark:hover:border-gray-500 transition-all duration-200 bg-white dark:bg-gray-800 group disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isGoogleLoading ? (
            <Loader2 size={20} className="animate-spin mr-2" />
          ) : (
            <svg className="h-5 w-5 mr-3" viewBox="0 0 24 24">
              <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4" />
              <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853" />
              <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.84z" fill="#FBBC05" />
              <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335" />
            </svg>
          )}
          <span className="text-gray-600 dark:text-gray-300 font-medium text-sm">
            {isGoogleLoading ? t('common.loading') : t('auth.signInGoogle')}
          </span>
        </button>
        <p className="text-center mt-8 text-sm text-gray-500 dark:text-gray-400">
          {t('auth.noAccount')}
          <button type="button" onClick={onSwitchToSignup} className="text-brand-green hover:text-brand-dark dark:hover:text-brand-light font-semibold hover:underline ml-1">{t('auth.signUp')}</button>
        </p>
      </div>
    </section>
  );
};

// ==========================================
// COMPONENT: SIGNUP SCREEN
// ==========================================
const SignupScreen = ({ onSignupSuccess, onSwitchToLogin }) => {
  const { t } = useTranslation();
  const [formData, setFormData] = useState({
    fullName: "",
    mobile: "",
    email: "",
    password: "",
    confirmPassword: ""
  });
  const [errors, setErrors] = useState({});
  const [isLoading, setIsLoading] = useState(false);
  const [apiError, setApiError] = useState("");

  const handleChange = (e) => {
    const { name, value } = e.target;
    if (name === "mobile") {
      const onlyNums = value.replace(/\D/g, '');
      if (onlyNums.length <= 10) {
        setFormData(prev => ({ ...prev, [name]: onlyNums }));
        if (onlyNums.length > 0 && onlyNums.length < 10) {
          setErrors(prev => ({ ...prev, mobile: "Mobile number must be exactly 10 digits" }));
        } else {
          setErrors(prev => ({ ...prev, mobile: "" }));
        }
      }
    } else if (name === "fullName") {
      if (!/[0-9]/.test(value)) {
        setFormData(prev => ({ ...prev, [name]: value }));
      }
    } else {
      setFormData(prev => ({ ...prev, [name]: value }));
    }
  };

  const validate = () => {
    let tempErrors = {};
    let isValid = true;
    if (formData.fullName.length < 2) {
      tempErrors.fullName = "Name must be at least 2 characters";
      isValid = false;
    }
    if (formData.mobile && formData.mobile.length !== 10) {
      tempErrors.mobile = "Mobile number must be exactly 10 digits";
      isValid = false;
    }
    if (!/\S+@\S+\.\S+/.test(formData.email)) {
      tempErrors.email = "Invalid email format";
      isValid = false;
    }
    if (formData.password.length < 6) {
      tempErrors.password = "Password must be at least 6 characters";
      isValid = false;
    }
    if (formData.password !== formData.confirmPassword) {
      tempErrors.confirmPassword = "Passwords do not match";
      isValid = false;
    }
    setErrors(tempErrors);
    return isValid;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) return;

    setIsLoading(true);
    setApiError("");

    try {
      await authAPI.register(formData);
      onSignupSuccess();
    } catch (err) {
      setApiError(err.message || "Registration failed. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <section className="relative z-10 w-full h-full flex items-center justify-center p-4 animate-fade-in overflow-y-auto">
      <div className="glass-card w-full max-w-md rounded-2xl p-6 md:p-8 border border-white/50 mt-10 mb-10">
        <div className="text-center mb-6">
          <img src={LOGO_URL} alt="EchoLive Logo" className="w-14 h-14 mx-auto mb-2 object-contain" />
          <h2 className="text-2xl font-bold text-gray-800">{t('auth.registerTitle')}</h2>
          <p className="text-gray-500 text-sm">{t('auth.registerSubtitle')}</p>
        </div>

        {apiError && (
          <div className="mb-4 p-3 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg text-red-600 dark:text-red-400 text-sm flex items-center">
            <AlertCircle size={16} className="mr-2" />
            {apiError}
          </div>
        )}

        <form className="space-y-4" onSubmit={handleSubmit}>
          <div className="relative">
            <label className="text-xs font-semibold text-gray-600 ml-1">{t('auth.fullName')}</label>
            <input
              type="text"
              name="fullName"
              value={formData.fullName}
              onChange={handleChange}
              className={`w-full px-4 py-2.5 rounded-lg border ${errors.fullName ? 'border-red-500 bg-red-50' : 'border-gray-200 focus:border-brand-green'} outline-none transition-all`}
              placeholder="Enter your full name"
            />
            {errors.fullName && <p className="text-red-500 text-xs mt-1 ml-1">{errors.fullName}</p>}
          </div>

          <div className="relative">
            <label className="text-xs font-semibold text-gray-600 ml-1">{t('auth.mobile')}</label>
            <input
              type="text"
              name="mobile"
              value={formData.mobile}
              onChange={handleChange}
              className={`w-full px-4 py-2.5 rounded-lg border ${errors.mobile ? 'border-red-500 bg-red-50' : 'border-gray-200 focus:border-brand-green'} outline-none transition-all`}
              placeholder="Enter 10-digit mobile number"
            />
            {errors.mobile && <p className="text-red-500 text-xs mt-1 ml-1">{errors.mobile}</p>}
          </div>

          <div className="relative">
            <label className="text-xs font-semibold text-gray-600 ml-1">{t('auth.email')}</label>
            <input
              type="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              className={`w-full px-4 py-2.5 rounded-lg border ${errors.email ? 'border-red-500 bg-red-50' : 'border-gray-200 focus:border-brand-green'} outline-none transition-all`}
              placeholder="Enter your email"
            />
            {errors.email && <p className="text-red-500 text-xs mt-1 ml-1">{errors.email}</p>}
          </div>

          <div className="relative">
            <label className="text-xs font-semibold text-gray-600 ml-1">{t('auth.password')}</label>
            <input
              type="password"
              name="password"
              value={formData.password}
              onChange={handleChange}
              className={`w-full px-4 py-2.5 rounded-lg border ${errors.password ? 'border-red-500 bg-red-50' : 'border-gray-200 focus:border-brand-green'} outline-none transition-all`}
              placeholder="Create a password"
            />
            {errors.password && <p className="text-red-500 text-xs mt-1 ml-1">{errors.password}</p>}
          </div>

          <div className="relative">
            <label className="text-xs font-semibold text-gray-600 ml-1">{t('auth.confirmPassword')}</label>
            <input
              type="password"
              name="confirmPassword"
              value={formData.confirmPassword}
              onChange={handleChange}
              className={`w-full px-4 py-2.5 rounded-lg border ${errors.confirmPassword ? 'border-red-500 bg-red-50' : 'border-gray-200 focus:border-brand-green'} outline-none transition-all`}
              placeholder="Repeat password"
            />
            {errors.confirmPassword && <p className="text-red-500 text-xs mt-1 ml-1">{errors.confirmPassword}</p>}
          </div>

          <button
            type="submit"
            disabled={isLoading}
            className="w-full py-3 mt-4 bg-brand-green hover:bg-brand-dark text-white rounded-lg font-bold shadow-lg shadow-brand-green/20 transform transition-all active:scale-95 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
          >
            {isLoading ? (
              <><Loader2 size={20} className="animate-spin mr-2" /> {t('common.loading')}</>
            ) : (
              t('auth.signUp')
            )}
          </button>
        </form>

        <p className="text-center mt-6 text-sm text-gray-500">
          {t('auth.hasAccount')}
          <button onClick={onSwitchToLogin} className="text-brand-green font-semibold hover:underline ml-1">{t('auth.login')}</button>
        </p>
      </div>
    </section>
  );
};

// --- Lottie Script Hook ---
const useLottieScript = () => {
  useEffect(() => {
    if (!document.querySelector('script[src*="dotlottie-player"]')) {
      const script = document.createElement('script');
      script.src = "https://unpkg.com/@dotlottie/player-component@latest/dist/dotlottie-player.mjs";
      script.type = "module";
      document.body.appendChild(script);
    }
  }, []);
};

const SuccessScreen = ({ onFinish }) => {
  useLottieScript();
  useEffect(() => {
    const timer = setTimeout(onFinish, 3000);
    return () => clearTimeout(timer);
  }, [onFinish]);

  return (
    <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-white animate-fade-in">
      <div className="w-64 h-64">
        <dotlottie-player
          src={SUCCESS_LOTTIE}
          background="transparent"
          speed="1"
          style={{ width: '100%', height: '100%' }}
          autoplay
        ></dotlottie-player>
      </div>
      <h2 className="text-2xl font-bold text-gray-800 mt-4 animate-slide-up">Login Successful 🎉</h2>
      <p className="text-gray-500 mt-2 animate-slide-up" style={{ animationDelay: '0.2s' }}>Welcome back to EchoLive. Loading dashboard...</p>
    </div>
  );
};

const RegistrationSuccessScreen = ({ onFinish }) => {
  useLottieScript();
  useEffect(() => {
    const timer = setTimeout(onFinish, 3000);
    return () => clearTimeout(timer);
  }, [onFinish]);

  return (
    <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-white animate-fade-in">
      <div className="w-64 h-64">
        <dotlottie-player
          src={REGISTRATION_SUCCESS_LOTTIE}
          background="transparent"
          speed="1"
          style={{ width: '100%', height: '100%' }}
          loop={false}
          autoplay
        ></dotlottie-player>
      </div>
      <h2 className="text-2xl font-bold text-gray-800 mt-4 animate-slide-up">Welcome to EchoLive 🎉</h2>
      <p className="text-center text-gray-500 mt-2 animate-slide-up whitespace-pre-line" style={{ animationDelay: '0.2s' }}>
        Your account has been created successfully.<br />Preparing your dashboard...
      </p>
    </div>
  );
};

// ==========================================
// COMPONENT: DASHBOARD (MAIN)
// ==========================================
const Dashboard = ({ onLogout }) => {
  const { t } = useTranslation();
  // Get user from storage
  const storedUser = storage.getUser();

  const defaultSettings = {
    profile: {
      name: storedUser?.name || 'User',
      email: storedUser?.email || 'user@echolive.com',
      mobile: storedUser?.mobile || '',
      avatar: storedUser?.avatar_url || ''
    },
    notifications: { email: true, stream: true, community: false, processing: true },
    privacy: {},
    stream: { autoCamera: false, autoCaption: true, language: 'en-US' },
    audio: { noiseReduction: true, voiceClarity: true, fontSize: 'Medium' },
    theme: { mode: 'light', accentColor: '#2ecc71' },
    language: 'en-US'
  };

  const [activeMenu, setActiveMenu] = useState('dashboard');
  const [toast, setToast] = useState(null);
  const [isChatbotOpen, setIsChatbotOpen] = useState(false);
  const [settings, setSettings] = useState(() => {
    const saved = localStorage.getItem('echoLiveSettings');
    if (saved) {
      const parsed = JSON.parse(saved);
      // Update profile with stored user data if available
      if (storedUser) {
        parsed.profile = {
          ...parsed.profile,
          name: storedUser.name || parsed.profile.name,
          email: storedUser.email || parsed.profile.email,
          mobile: storedUser.mobile || parsed.profile.mobile,
          avatar: storedUser.avatar_url || parsed.profile.avatar
        };
      }
      return parsed;
    }
    return defaultSettings;
  });

  useEffect(() => {
    localStorage.setItem('echoLiveSettings', JSON.stringify(settings));
    const root = document.documentElement;
    root.style.setProperty('--brand-primary', settings.theme.accentColor);
    if (settings.theme.mode === 'dark') {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
  }, [settings]);

  const updateSettings = (section, newState) => {
    if (section === 'theme' || section === 'language') {
      if (section === 'language') setSettings(prev => ({ ...prev, language: newState }));
      else setSettings(prev => ({ ...prev, theme: newState }));
    } else if (section === 'profile') {
      setSettings(prev => ({ ...prev, profile: newState }));
    } else {
      setSettings(prev => ({ ...prev, [section]: newState }));
    }
  };

  const showToast = (message, type = 'success') => {
    setToast({ message, type });
  };

  // Main Menu Items
  const menuItems = [
    { id: 'dashboard', label: t('nav.dashboard'), icon: LayoutDashboard },
    { id: 'translation', label: 'Live Translation', icon: Globe },
    { id: 'settings', label: t('nav.settings'), icon: Settings },
  ];

  return (
    <div className="flex min-h-screen bg-brand-bg font-sans transition-colors duration-300">
      <GlobalStyles />
      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}

      <aside className="fixed left-0 top-0 h-screen w-64 bg-white dark:bg-gray-800 border-r border-gray-100 dark:border-gray-700 flex flex-col z-30 shadow-sm hidden md:flex transition-colors">
        <div className="h-20"></div>
        <nav className="flex-1 px-4 py-6 space-y-2">
          {menuItems.map((item) => (
            <button
              key={item.id}
              onClick={() => setActiveMenu(item.id)}
              className={`w-full flex items-center px-4 py-3 rounded-xl transition-all duration-200 group ${activeMenu === item.id ? 'bg-brand-light dark:bg-gray-700 text-brand-dark dark:text-brand-primary font-semibold shadow-sm' : 'text-gray-500 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-gray-700 hover:text-gray-800 dark:hover:text-gray-200'}`}
            >
              <item.icon size={20} className={`mr-3 ${activeMenu === item.id ? 'text-brand-green' : 'text-gray-400 group-hover:text-gray-600 dark:group-hover:text-gray-300'}`} />
              {item.label}
            </button>
          ))}
        </nav>
        <div className="p-4 border-t border-gray-100 dark:border-gray-700">
          <button onClick={onLogout} className="w-full flex items-center px-4 py-3 text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-xl transition-colors">
            <LogOut size={20} className="mr-3" />
            {t('common.logout')}
          </button>
        </div>
      </aside>

      <div className="flex-1 md:ml-64 flex flex-col min-h-screen">
        <header className="fixed top-0 right-0 left-0 md:left-64 h-20 bg-white/90 dark:bg-gray-800/90 backdrop-blur-md border-b border-gray-100 dark:border-gray-700 z-20 flex items-center justify-between px-6 md:px-10 transition-colors">
          <div className="flex items-center">
            <img src={LOGO_URL} alt="EchoLive" className="h-10 w-auto object-contain mr-3" />
            <span className="text-xl font-bold text-gray-800 dark:text-white hidden sm:block">Echo<span className="text-brand-green">Live</span></span>
          </div>

          {/* Language Switcher - Enables full app translation */}
          <div className="hidden md:flex">
            <LanguageSwitcher variant="compact" />
          </div>

          <div className="flex items-center space-x-4 md:space-x-6">
            <button className="relative p-2 text-gray-400 dark:text-gray-300 hover:text-brand-green transition">
              <Bell size={20} />
              {settings.notifications.email && <span className="absolute top-2 right-2 w-2 h-2 bg-red-500 rounded-full border border-white"></span>}
            </button>
            <button onClick={() => setActiveMenu('settings')} className={`p-2 transition ${activeMenu === 'settings' ? 'text-brand-green' : 'text-gray-400 dark:text-gray-300 hover:text-brand-green'}`}>
              <Settings size={20} />
            </button>
            <div className="flex items-center space-x-3 cursor-pointer" onClick={() => setActiveMenu('settings')}>
              <div className="text-right hidden md:block">
                <p className="text-sm font-bold text-gray-800 dark:text-gray-100">{settings.profile.name}</p>
                <p className="text-xs text-brand-green font-medium">Online</p>
              </div>
              <div className="w-10 h-10 rounded-full bg-brand-light dark:bg-gray-700 border-2 border-brand-green p-0.5">
                <img src={settings.profile.avatar || "https://api.dicebear.com/7.x/avataaars/svg?seed=Felix"} alt="User" className="w-full h-full rounded-full" />
              </div>
            </div>
          </div>
        </header>

        <main className="mt-20 p-6 md:p-10 bg-brand-bg dashboard-scroll overflow-y-auto min-h-[calc(100vh-80px)]">
          {activeMenu === 'dashboard' && (
            <section className="animate-fade-in">
              <h1 className="text-2xl font-bold text-gray-800 dark:text-white mb-6">Hello, {settings.profile.name.split(' ')[0]}! 👋</h1>

              {/* Render the Dashboard Flow Component */}
              <UploadDashboard />

            </section>
          )}

          {activeMenu === 'translation' && (
            <div className="max-w-6xl mx-auto animate-fade-in">
              <div className="mb-6 flex items-center justify-between">
                <div>
                  <h2 className="text-2xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-gray-900 to-gray-600 dark:from-white dark:to-gray-300">
                    Live Translation Studio
                  </h2>
                  <p className="text-gray-500 mt-1">Real-time AI Captioning & Translation</p>
                </div>
                <button
                  onClick={() => setActiveMenu('dashboard')}
                  className="px-4 py-2 text-sm text-gray-500 hover:text-gray-900 dark:text-gray-400 dark:hover:text-white"
                >
                  Back to Dashboard
                </button>
              </div>

              <div className="bg-white dark:bg-gray-800 rounded-3xl shadow-xl overflow-hidden border border-gray-100 dark:border-gray-700">
                <LiveTranslationPlayer
                  onBack={() => setActiveMenu('dashboard')}
                  isUploadedFile={true}
                  targetLanguage={settings.language === 'en' ? 'Tamil' : (settings.language === 'ta' ? 'English' : 'Tamil')}
                />
              </div>
            </div>
          )}

          {activeMenu === 'settings' && (
            <SettingsView
              settings={settings}
              updateSettings={updateSettings}
              showToast={showToast}
              onLogout={onLogout}
            />
          )}
        </main>
      </div>

      {/* Chatbot Toggle Button */}
      <button
        onClick={() => setIsChatbotOpen(true)}
        className="fixed bottom-8 right-8 z-50 chatbot-float cursor-pointer hover:scale-110 transition-transform"
      >
        <img
          src={CHATBOT_ICON}
          alt="AI Support"
          className="w-16 h-16 rounded-full shadow-2xl shadow-brand-green/40 border-2 border-white dark:border-gray-800"
        />
      </button>

      {/* Chatbot Modal */}
      <AnimatePresence>
        {isChatbotOpen && (
          <Chatbot onClose={() => setIsChatbotOpen(false)} />
        )}
      </AnimatePresence>
    </div>
  );
};

// ==========================================
// COMPONENT: MAIN APP (ROUTER)
// ==========================================
export default function App() {
  const [page, setPage] = useState('splash');
  const [isCheckingAuth, setIsCheckingAuth] = useState(true);

  // Check authentication status on mount
  useEffect(() => {
    const checkAuth = async () => {
      if (authAPI.isAuthenticated()) {
        // Verify the token is still valid
        const isValid = await authAPI.verifyToken();
        if (isValid) {
          setPage('dashboard');
        } else {
          setPage('login');
        }
      } else {
        // Small delay for splash effect
        setTimeout(() => setPage('login'), 2500);
      }
      setIsCheckingAuth(false);
    };

    checkAuth();
  }, []);

  const handleSplashComplete = () => {
    if (authAPI.isAuthenticated()) {
      setPage('dashboard');
    } else {
      setPage('login');
    }
  };

  const handleLoginSuccess = () => setPage('success');
  const handleSignupSuccess = () => setPage('signupSuccess');
  const handleSuccessFinish = () => setPage('dashboard');

  const handleLogout = () => {
    authAPI.logout();
    setPage('login');
  };

  return (
    <div className="relative w-full h-full">
      <GlobalStyles />
      <div className="fixed inset-0 z-0 bg-gradient-animate"></div>

      {page === 'splash' && <SplashScreen onComplete={handleSplashComplete} />}
      {page === 'login' && <LoginScreen onLoginSuccess={handleLoginSuccess} onSwitchToSignup={() => setPage('signup')} />}
      {page === 'signup' && <SignupScreen onSignupSuccess={handleSignupSuccess} onSwitchToLogin={() => setPage('login')} />}
      {page === 'success' && <SuccessScreen onFinish={handleSuccessFinish} />}
      {page === 'signupSuccess' && <RegistrationSuccessScreen onFinish={handleSuccessFinish} />}
      {page === 'dashboard' && <Dashboard onLogout={handleLogout} />}
    </div>
  );
}