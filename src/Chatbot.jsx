import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
    Mic, Video, Globe, Settings, FileText, Send, Paperclip, X,
    MoreVertical, StopCircle, Sparkles, Link, Plus, Search,
    MessageSquare, User, LogOut, Menu, PanelLeftClose, PanelLeftOpen
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

// --- Configuration & Constants ---
const WS_URL = "ws://localhost:8000/ws/echolive-chat";
const apiKey = "AIzaSyD8_iBDXiBY1jpjYusWsL0WPRrGWIY2oto"; // API Key injected by environment

// NEW WHITE & GREEN THEME (Logo Match)
const COLORS = {
    bg: "bg-[#FFFFFF]",          // Pure White
    sidebarBg: "bg-[#F9FAFB]",   // Light Gray Sidebar
    header: "bg-[#FFFFFF]",      // Pure White Header
    userBubble: "bg-[#059669]",  // Emerald Green
    botBubble: "bg-[#F3F4F6]",   // Light Gray
    inputBg: "bg-[#FFFFFF]",     // White Input
    accentBlue: "text-[#059669]",
    accentGreen: "text-[#059669]",
    border: "border-[#E5E7EB]",  // Light Gray Border
    textMain: "text-[#1F2937]",  // Dark Gray
    textSec: "text-[#6B7280]",   // Medium Gray
    buttonBg: "bg-[#F3F4F6]",    // Light button background
    buttonHover: "hover:bg-[#E5E7EB]", // Button hover state
    sidebarHover: "hover:bg-[#E5E7EB]" // Sidebar hover
};

const LANGUAGES = [
    { code: 'en', label: 'English' },
    { code: 'hi', label: 'Hindi' },
    { code: 'ta', label: 'Tamil' },
    { code: 'es', label: 'Spanish' },
];

const MOCK_HISTORY = [
    { id: 1, title: "Chatbot Name Ideas" },
    { id: 2, title: "Resume Building Guide" },
    { id: 3, title: "Exam-focused Answer Compilation" },
    { id: 4, title: "V-Model Software Testing" },
    { id: 5, title: "UI/UX Design Techniques" },
    { id: 6, title: "Reduce PPT Size Tips" },
    { id: 7, title: "Likhati in Persian Sanskrit" },
    { id: 8, title: "Hindu Cremation Practices" },
    { id: 9, title: "Netlify deploy setup" },
];

export default function EchoLiveGeminiChatbot({ onClose }) {
    // --- State ---
    const [messages, setMessages] = useState([
        {
            id: 1,
            type: 'bot',
            content: 'Hi! I\'m StudyHub AI. I can help you caption live events, translate speech, or clone voices. How can we get started?',
            timestamp: new Date()
        }
    ]);
    const [inputValue, setInputValue] = useState("");
    const [currentLang, setCurrentLang] = useState(LANGUAGES[0]);
    const [status, setStatus] = useState("connecting");
    const [isTyping, setIsTyping] = useState(false);
    const [showLangMenu, setShowLangMenu] = useState(false);
    const [uploadProgress, setUploadProgress] = useState(0);
    const [isAiGenerating, setIsAiGenerating] = useState(false);
    const [isListening, setIsListening] = useState(false);
    const [isSidebarOpen, setIsSidebarOpen] = useState(true); // Sidebar State
    const [searchQuery, setSearchQuery] = useState("");

    // --- Refs ---
    const ws = useRef(null);
    const messagesEndRef = useRef(null);
    const fileInputRef = useRef(null);
    const reconnectAttempts = useRef(0);

    // --- WebSocket Logic ---
    const connectWebSocket = useCallback(() => {
        try {
            ws.current = new WebSocket(WS_URL);

            ws.current.onopen = () => {
                setStatus("live");
                reconnectAttempts.current = 0;
                console.log("Connected to EchoLive WS");
            };

            ws.current.onmessage = (event) => {
                const data = JSON.parse(event.data);
                if (data.type === 'bot') {
                    setIsTyping(false);
                    addMessage('bot', data.content, data.lang);
                } else if (data.type === 'status') {
                    if (data.progress) setUploadProgress(data.progress);
                }
            };

            ws.current.onclose = () => {
                setStatus("offline");
                if (reconnectAttempts.current < 5) {
                    reconnectAttempts.current += 1;
                    setTimeout(connectWebSocket, 3000);
                }
            };

            ws.current.onerror = () => setStatus("offline");

        } catch (err) {
            setStatus("offline");
        }
    }, []);

    useEffect(() => {
        connectWebSocket();
        return () => ws.current?.close();
    }, [connectWebSocket]);

    // --- Auto-scroll ---
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages, isTyping]);

    // --- Gemini API Logic ---
    const callGemini = async (prompt) => {
        setIsAiGenerating(true);
        try {
            const response = await fetch(
                `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-09-2025:generateContent?key=${apiKey}`,
                {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        contents: [{ parts: [{ text: prompt }] }]
                    })
                }
            );
            const data = await response.json();
            return data.candidates?.[0]?.content?.parts?.[0]?.text;
        } catch (error) {
            console.error("Gemini API Error:", error);
            return null;
        } finally {
            setIsAiGenerating(false);
        }
    };

    const handleAiSummarize = async () => {
        if (messages.length < 2) return;
        addMessage('user', "✨ Summarize this conversation");
        setIsTyping(true);
        const transcript = messages.map(m => `${m.type === 'user' ? 'User' : 'Assistant'}: ${m.content}`).join('\n');
        const prompt = `You are an expert live event captioner. Summarize the following event transcript into 3-4 concise, professional bullet points:\n\n${transcript}`;
        const summary = await callGemini(prompt);
        setIsTyping(false);
        if (summary) {
            addMessage('bot', `✨ **Event Summary**:\n\n${summary}`, 'en');
        } else {
            addMessage('bot', "Sorry, I couldn't generate the summary at this moment.", 'en');
        }
    };

    const handleAiPolish = async () => {
        if (!inputValue.trim()) return;
        const originalText = inputValue;
        setInputValue("✨ Polishing...");
        setIsAiGenerating(true);
        const prompt = `Rewrite the following text to be professional, clear, and concise for a live event caption or question. Output ONLY the rewritten text:\n\n"${originalText}"`;
        const polished = await callGemini(prompt);
        if (polished) {
            setInputValue(polished.trim());
        } else {
            setInputValue(originalText);
        }
        setIsAiGenerating(false);
    };

    // --- Actions ---
    const addMessage = (type, content, lang) => {
        setMessages(prev => [...prev, {
            id: Date.now(),
            type,
            content,
            lang,
            timestamp: new Date()
        }]);
    };

    const handleSendMessage = () => {
        if (!inputValue.trim()) return;
        addMessage('user', inputValue);
        setIsTyping(true);
        setInputValue("");
        if (ws.current?.readyState === WebSocket.OPEN) {
            ws.current.send(JSON.stringify({
                type: "message",
                content: inputValue,
                lang: currentLang.code
            }));
        } else {
            setTimeout(() => {
                setIsTyping(false);
                addMessage('bot', "(Offline) Message queued. Check server connection.");
            }, 1000);
        }
    };

    const handleQuickAction = (type, payload = {}) => {
        const actionMap = {
            'start_live': "🎤 Starting Live Captioning...",
            'upload': "📹 Select a video to upload...",
            'video_link': "🔗 Please paste your video URL...",
            'status': "⚙️ Checking system status...",
            'download': "📄 Preparing transcript download..."
        };

        if (type === 'upload') {
            fileInputRef.current?.click();
            return;
        }

        if (type === 'lang') {
            setShowLangMenu(!showLangMenu);
            return;
        }

        if (type === 'ai_summary') {
            handleAiSummarize();
            return;
        }

        addMessage('user', actionMap[type] || "Processing...");

        if (ws.current?.readyState === WebSocket.OPEN) {
            ws.current.send(JSON.stringify({ type, ...payload }));
        }
    };

    const handleFileUpload = (e) => {
        const file = e.target.files[0];
        if (file) {
            addMessage('user', `📹 Uploading: ${file.name}`);
            let progress = 0;
            const interval = setInterval(() => {
                progress += 20;
                setUploadProgress(progress);
                if (progress >= 100) {
                    clearInterval(interval);
                    setUploadProgress(0);
                    addMessage('bot', "Upload complete. Processing started.");
                }
            }, 400);
        }
    };

    const handleNewChat = () => {
        setMessages([{
            id: Date.now(),
            type: 'bot',
            content: 'Starting a new session. How can I help you now?',
            timestamp: new Date()
        }]);
    };

    // --- Render Helpers ---
    const StatusDot = () => {
        const colors = { live: "bg-[#059669]", connecting: "bg-[#EAB308]", offline: "bg-[#EF4444]" };
        const labels = { live: "Live", connecting: "Connecting...", offline: "Offline" };
        return (
            <div className="flex items-center gap-2 px-3 py-1 rounded-full bg-gray-50 border border-gray-200">
                <span className={`w-2 h-2 rounded-full ${colors[status]} shadow-sm animate-pulse`} />
                <span className="text-xs font-medium text-gray-600 tracking-wide uppercase">{labels[status]}</span>
            </div>
        );
    };

    return (
        <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.95 }}
            className={`fixed inset-0 z-[100] flex ${COLORS.bg} font-sans overflow-hidden ${COLORS.textMain}`}
        >

            {/* --- SIDEBAR --- */}
            <AnimatePresence>
                {isSidebarOpen && (
                    <motion.aside
                        initial={{ width: 0, opacity: 0 }}
                        animate={{ width: 280, opacity: 1 }}
                        exit={{ width: 0, opacity: 0 }}
                        className={`flex-shrink-0 flex flex-col h-full ${COLORS.sidebarBg} border-r ${COLORS.border} hidden md:flex`}
                    >
                        {/* Sidebar Header */}
                        <div className="p-3 space-y-2">
                            <button
                                onClick={handleNewChat}
                                className={`w-full flex items-center gap-3 px-3 py-3 rounded-lg border border-gray-200 bg-white hover:bg-gray-50 transition-colors text-sm font-medium text-gray-700 shadow-sm text-left`}
                            >
                                <div className="p-1 bg-[#059669] rounded-md text-white">
                                    <Plus size={16} />
                                </div>
                                <span>New chat</span>
                            </button>

                            <div className="relative">
                                <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                                <input
                                    type="text"
                                    placeholder="Search chats..."
                                    value={searchQuery}
                                    onChange={(e) => setSearchQuery(e.target.value)}
                                    className="w-full bg-white border border-gray-200 rounded-lg pl-9 pr-3 py-2 text-sm focus:outline-none focus:border-[#059669]"
                                />
                            </div>
                        </div>

                        {/* History List */}
                        <div className="flex-1 overflow-y-auto px-3 py-2 space-y-4 scrollbar-thin scrollbar-thumb-gray-200">

                            <div>
                                <h3 className="text-xs font-semibold text-gray-400 px-3 mb-2 uppercase tracking-wider">Your chats</h3>
                                <div className="space-y-1">
                                    {MOCK_HISTORY.filter(chat => chat.title.toLowerCase().includes(searchQuery.toLowerCase())).map((chat) => (
                                        <button
                                            key={chat.id}
                                            className="w-full text-left flex items-center gap-3 px-3 py-2.5 rounded-lg hover:bg-white hover:shadow-sm transition-all text-sm text-gray-600 group"
                                        >
                                            <MessageSquare size={16} className="text-gray-400 group-hover:text-[#059669]" />
                                            <span className="truncate">{chat.title}</span>
                                        </button>
                                    ))}
                                </div>
                            </div>

                        </div>

                        {/* Sidebar Footer (User) */}
                        <div className="p-3 border-t border-gray-200">
                            <button className="w-full flex items-center gap-3 px-3 py-2 rounded-lg hover:bg-white transition-colors text-sm text-gray-700">
                                <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-[#059669] to-teal-400 flex items-center justify-center text-white font-bold text-xs">
                                    SR
                                </div>
                                <div className="flex-1 text-left">
                                    <p className="font-medium">Suyambu Raja</p>
                                    <p className="text-xs text-gray-400">Free Plan</p>
                                </div>
                                <Settings size={16} className="text-gray-400" />
                            </button>
                        </div>
                    </motion.aside>
                )}
            </AnimatePresence>

            {/* --- MAIN CONTENT --- */}
            <div className="flex-1 flex flex-col h-full relative">

                {/* Header */}
                <header className={`flex items-center justify-between px-4 py-3 border-b ${COLORS.border} bg-white z-20`}>
                    <div className="flex items-center gap-3">
                        {/* Sidebar Toggle */}
                        <button
                            onClick={() => setIsSidebarOpen(!isSidebarOpen)}
                            className="p-2 rounded-lg hover:bg-gray-100 text-gray-500 transition-colors"
                        >
                            {isSidebarOpen ? <PanelLeftClose size={20} /> : <PanelLeftOpen size={20} />}
                        </button>

                        <img
                            src="https://pub-141831e61e69445289222976a15b6fb3.r2.dev/Image_to_url_V2/ECHOLIVE_LOGO_imgupscaler-ai_General_4K-removebg-p-imagetourl.cloud-1770269871223-klkg8o.png"
                            alt="StudyHub Logo"
                            className="w-8 h-8 object-contain"
                        />
                        <div className="hidden sm:block">
                            <h1 className="text-lg font-bold leading-tight text-gray-800">StudyHub AI</h1>
                        </div>
                    </div>
                    <div className="flex items-center gap-4">
                        <StatusDot />
                        <button
                            onClick={onClose}
                            className="p-2 rounded-lg hover:bg-gray-100 text-gray-500 transition-colors"
                        >
                            <X size={20} />
                        </button>
                    </div>
                </header>

                {/* Messages */}
                <main className="flex-1 overflow-y-auto relative scrollbar-thin scrollbar-thumb-gray-200 scrollbar-track-transparent">
                    <div className="max-w-4xl mx-auto px-4 pt-6 pb-48 space-y-6">

                        <AnimatePresence initial={false}>
                            {messages.map((msg) => (
                                <motion.div
                                    key={msg.id}
                                    initial={{ opacity: 0, y: 20 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    transition={{ duration: 0.4, ease: "easeOut" }}
                                    className={`flex w-full ${msg.type === 'bot' ? 'justify-start' : 'justify-end'}`}
                                >
                                    <div className={`
                    relative max-w-[85%] md:max-w-[75%] p-4 rounded-2xl text-[15px] leading-relaxed shadow-sm border border-transparent
                    ${msg.type === 'bot'
                                            ? `${COLORS.botBubble} rounded-tl-sm text-gray-800 border-gray-100`
                                            : `${COLORS.userBubble} rounded-tr-sm text-white`}
                  `}>
                                        <div className="whitespace-pre-wrap">{msg.content}</div>
                                        <div className={`flex items-center justify-end gap-2 mt-2 text-[10px] uppercase tracking-wider font-semibold ${msg.type === 'bot' ? 'text-gray-400' : 'text-green-100'}`}>
                                            {msg.lang && <span>{msg.lang}</span>}
                                            <span>{msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                                        </div>
                                    </div>
                                </motion.div>
                            ))}
                        </AnimatePresence>

                        {/* Typing Indicator */}
                        {isTyping && (
                            <motion.div
                                initial={{ opacity: 0 }} animate={{ opacity: 1 }}
                                className="flex justify-start w-full"
                            >
                                <div className={`${COLORS.botBubble} p-4 rounded-2xl rounded-tl-sm shadow-sm border border-gray-100 flex gap-1.5 items-center`}>
                                    {[0, 1, 2].map(i => (
                                        <motion.div
                                            key={i}
                                            className="w-2 h-2 rounded-full bg-[#059669]"
                                            animate={{ y: [0, -6, 0] }}
                                            transition={{ duration: 0.8, repeat: Infinity, delay: i * 0.2 }}
                                        />
                                    ))}
                                </div>
                            </motion.div>
                        )}

                        {/* Upload Progress */}
                        {uploadProgress > 0 && (
                            <div className="w-full max-w-md mx-auto bg-gray-100 rounded-full h-1 overflow-hidden mt-4">
                                <motion.div
                                    className="h-full bg-[#059669]"
                                    initial={{ width: 0 }}
                                    animate={{ width: `${uploadProgress}%` }}
                                />
                            </div>
                        )}

                        <div ref={messagesEndRef} />
                    </div>
                </main>

                {/* Input Area (Sticky Bottom) */}
                <div className={`absolute bottom-0 left-0 w-full bg-white/80 backdrop-blur-sm border-t ${COLORS.border} pb-6 pt-2 z-10`}>
                    <div className="max-w-4xl mx-auto px-4">

                        {/* Quick Actions */}
                        <div className="flex items-center gap-2 mb-3 overflow-x-auto pb-2 scrollbar-hide">
                            {[
                                { id: 'upload', icon: <Video size={16} className="text-[#059669]" />, label: "Upload" },
                                { id: 'video_link', icon: <Link size={16} className="text-[#059669]" />, label: "Video Link" },
                                { id: 'ai_summary', icon: <Sparkles size={16} className="text-[#059669]" />, label: "Summarize" },
                                { id: 'download', icon: <FileText size={16} className="text-[#059669]" />, label: "Transcript" },
                            ].map((action) => (
                                <button
                                    key={action.id}
                                    onClick={() => handleQuickAction(action.id)}
                                    className={`flex items-center gap-2 px-4 py-2 ${COLORS.buttonBg} ${COLORS.buttonHover} rounded-full text-sm font-medium text-gray-700 transition-colors whitespace-nowrap border border-[#059669] shadow-sm`}
                                >
                                    {action.icon}
                                    <span>{action.label}</span>
                                </button>
                            ))}

                            {/* Language Selector */}
                            <div className="relative">
                                <button
                                    onClick={() => handleQuickAction('lang')}
                                    className={`flex items-center gap-2 px-4 py-2 ${COLORS.buttonBg} ${COLORS.buttonHover} rounded-full text-sm font-medium text-gray-700 transition-colors whitespace-nowrap border border-[#059669] shadow-sm`}
                                >
                                    <Globe size={16} className="text-[#059669]" />
                                    <span>{currentLang.code.toUpperCase()}</span>
                                </button>

                                {showLangMenu && (
                                    <div className="absolute bottom-full left-0 mb-2 w-40 bg-white rounded-xl shadow-xl border border-gray-200 overflow-hidden p-1 z-50">
                                        {LANGUAGES.map(lang => (
                                            <button
                                                key={lang.code}
                                                onClick={() => { setCurrentLang(lang); setShowLangMenu(false); }}
                                                className={`w-full text-left px-3 py-2 rounded-lg text-sm flex justify-between items-center ${currentLang.code === lang.code ? 'bg-green-50 text-green-700' : 'text-gray-700 hover:bg-gray-50'}`}
                                            >
                                                {lang.label}
                                                {currentLang.code === lang.code && <div className="w-1.5 h-1.5 rounded-full bg-[#059669]" />}
                                            </button>
                                        ))}
                                    </div>
                                )}
                            </div>
                        </div>

                        {/* Input Bar */}
                        <div className={`relative flex items-center gap-3 p-2 pl-4 rounded-[28px] ${COLORS.inputBg} border border-[#059669] shadow-sm transition-all focus-within:shadow-md`}>

                            <button
                                onClick={() => fileInputRef.current?.click()}
                                className="p-2 rounded-full hover:bg-gray-100 text-gray-500 transition-colors"
                            >
                                <Paperclip size={20} className="transform rotate-45" />
                            </button>

                            <input
                                type="text"
                                value={inputValue}
                                onChange={(e) => setInputValue(e.target.value)}
                                onKeyDown={(e) => e.key === 'Enter' && handleSendMessage()}
                                disabled={isAiGenerating}
                                placeholder={isAiGenerating ? "StudyHub is thinking..." : "Ask a question..."}
                                className="flex-1 bg-transparent border-none outline-none text-gray-800 placeholder-gray-400 text-base"
                            />

                            <AnimatePresence>
                                {inputValue.trim().length > 3 && !isAiGenerating && (
                                    <motion.button
                                        initial={{ scale: 0, opacity: 0 }}
                                        animate={{ scale: 1, opacity: 1 }}
                                        exit={{ scale: 0, opacity: 0 }}
                                        onClick={handleAiPolish}
                                        className="p-2 rounded-full bg-gradient-to-r from-[#059669] to-[#10B981] text-white shadow-md hover:shadow-lg hover:scale-105 transition-all"
                                        title="Polish with AI"
                                    >
                                        <Sparkles size={16} />
                                    </motion.button>
                                )}
                            </AnimatePresence>

                            <button
                                onClick={() => inputValue.trim() ? handleSendMessage() : setIsListening(true)}
                                className={`p-2.5 rounded-full transition-all duration-300 mr-1 ${inputValue.trim() ? 'bg-[#059669] text-white rotate-0' : 'bg-transparent text-gray-400 hover:bg-gray-100'}`}
                            >
                                {inputValue.trim() ? <Send size={18} /> : <Mic size={20} />}
                            </button>

                            <input
                                type="file"
                                ref={fileInputRef}
                                className="hidden"
                                onChange={handleFileUpload}
                                accept="video/*,audio/*"
                            />
                        </div>

                        <div className="text-center mt-3 pb-1">
                            <p className="text-[10px] text-gray-400">StudyHub AI can make mistakes. Please verify important information.</p>
                        </div>
                    </div>
                </div>

            </div>

            {/* --- MICROPHONE OVERLAY VIEW --- */}
            <AnimatePresence>
                {isListening && (
                    <motion.div
                        initial={{ opacity: 0, backdropFilter: "blur(0px)" }}
                        animate={{ opacity: 1, backdropFilter: "blur(8px)" }}
                        exit={{ opacity: 0, backdropFilter: "blur(0px)" }}
                        className="absolute inset-0 z-50 flex flex-col items-center justify-center bg-white/90"
                    >
                        <motion.button
                            whileHover={{ scale: 1.1 }}
                            whileTap={{ scale: 0.9 }}
                            onClick={() => setIsListening(false)}
                            className="absolute top-6 right-6 p-2 rounded-full bg-gray-100 hover:bg-gray-200 text-gray-500 shadow-sm"
                        >
                            <X size={24} />
                        </motion.button>

                        <div className="relative flex items-center justify-center">
                            {[0, 1, 2].map((i) => (
                                <motion.div
                                    key={i}
                                    className="absolute rounded-full border border-[#059669]"
                                    initial={{ width: "80px", height: "80px", opacity: 0.8 }}
                                    animate={{ width: "250px", height: "250px", opacity: 0 }}
                                    transition={{ duration: 2, repeat: Infinity, delay: i * 0.6, ease: "easeOut" }}
                                />
                            ))}
                            <motion.div
                                animate={{ y: [0, -10, 0] }}
                                transition={{ duration: 4, repeat: Infinity, ease: "easeInOut" }}
                                className="relative z-10 w-24 h-24 rounded-full bg-gradient-to-br from-[#059669] to-[#10B981] text-white flex items-center justify-center shadow-[0_10px_30px_rgba(5,150,105,0.4)]"
                            >
                                <Mic size={40} />
                            </motion.div>
                        </div>

                        <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: 0.2 }}
                            className="mt-12 text-center"
                        >
                            <h3 className="text-2xl font-bold text-gray-800">Listening...</h3>
                            <p className="mt-2 text-gray-500 font-medium">Speak clearly to capture your voice</p>
                        </motion.div>
                    </motion.div>
                )}
            </AnimatePresence>

        </motion.div>
    );
}
