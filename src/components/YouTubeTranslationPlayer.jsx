/**
 * YouTubeTranslationPlayer Component
 * 
 * Plays YouTube videos with translated captions.
 * Uses YouTube's caption track (when available) and translates via NLLB.
 * 
 * Limitation: Cannot capture YouTube audio directly due to browser CORS.
 * Instead, this uses YouTube's built-in captions and translates them.
 */

import React, { useRef, useState, useEffect, useCallback } from 'react';
import { ArrowLeft, Loader2, AlertCircle, Languages, Subtitles } from 'lucide-react';
import { useTranslation } from 'react-i18next';

// NLLB language code mapping
const LANGUAGE_TO_NLLB = {
    'English': 'eng_Latn',
    'Spanish': 'spa_Latn',
    'French': 'fra_Latn',
    'German': 'deu_Latn',
    'Hindi': 'hin_Deva',
    'Chinese': 'zho_Hans',
    'Japanese': 'jpn_Jpan',
    'Arabic': 'arb_Arab',
    'Tamil': 'tam_Taml',
    'Telugu': 'tel_Telu',
    'Korean': 'kor_Hang',
    'Portuguese': 'por_Latn',
    'Russian': 'rus_Cyrl',
    'Italian': 'ita_Latn'
};

const YouTubeTranslationPlayer = ({
    videoId,           // YouTube video ID (e.g., 'dQw4w9WgXcQ')
    sourceLanguage = 'English',
    targetLanguage,
    onBack
}) => {
    const { t } = useTranslation();
    const playerRef = useRef(null);
    const containerRef = useRef(null);

    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState(null);
    const [currentCaption, setCurrentCaption] = useState('');
    const [translatedCaption, setTranslatedCaption] = useState('');
    const [isTranslating, setIsTranslating] = useState(false);
    const [captionsAvailable, setCaptionsAvailable] = useState(false);

    const translationCacheRef = useRef({});
    const lastTranslatedTextRef = useRef('');

    // Load YouTube IFrame API
    useEffect(() => {
        if (!window.YT) {
            const tag = document.createElement('script');
            tag.src = 'https://www.youtube.com/iframe_api';
            const firstScriptTag = document.getElementsByTagName('script')[0];
            firstScriptTag.parentNode.insertBefore(tag, firstScriptTag);
        }

        // Wait for API to load
        const checkAPI = setInterval(() => {
            if (window.YT && window.YT.Player) {
                clearInterval(checkAPI);
                initializePlayer();
            }
        }, 100);

        return () => clearInterval(checkAPI);
    }, [videoId]);

    // Initialize YouTube player
    const initializePlayer = useCallback(() => {
        if (!containerRef.current) return;

        playerRef.current = new window.YT.Player(containerRef.current, {
            videoId: videoId,
            playerVars: {
                autoplay: 1,
                cc_load_policy: 1, // Show captions
                cc_lang_pref: 'en', // Prefer English captions
                modestbranding: 1,
                rel: 0
            },
            events: {
                onReady: onPlayerReady,
                onError: onPlayerError,
                onStateChange: onPlayerStateChange
            }
        });
    }, [videoId]);

    const onPlayerReady = (event) => {
        setIsLoading(false);

        // Check if captions are available
        const player = event.target;
        const captionTracks = player.getOption('captions', 'tracklist');

        if (captionTracks && captionTracks.length > 0) {
            setCaptionsAvailable(true);
            // Enable captions
            player.setOption('captions', 'track', { languageCode: 'en' });
        } else {
            setCaptionsAvailable(false);
        }
    };

    const onPlayerError = (event) => {
        setIsLoading(false);
        setError('Failed to load video. Please check the YouTube URL.');
    };

    const onPlayerStateChange = (event) => {
        // YT.PlayerState.PLAYING = 1
        if (event.data === 1) {
            startCaptionTracking();
        }
    };

    // Track captions (polling approach since YouTube doesn't expose caption events)
    const startCaptionTracking = useCallback(() => {
        const checkCaptions = setInterval(() => {
            if (playerRef.current && playerRef.current.getPlayerState() === 1) {
                // Try to get current caption text
                // Note: YouTube API doesn't directly expose captions content
                // This is a limitation we need to work around

                // For now, show a message that captions need manual translation
                // In a production app, you'd use YouTube Data API to fetch transcripts
            }
        }, 1000);

        return () => clearInterval(checkCaptions);
    }, []);

    // Translate text using backend API
    const translateText = async (text) => {
        if (!text || text === lastTranslatedTextRef.current) return;

        // Check cache
        const cacheKey = `${text}_${targetLanguage}`;
        if (translationCacheRef.current[cacheKey]) {
            setTranslatedCaption(translationCacheRef.current[cacheKey]);
            return;
        }

        try {
            setIsTranslating(true);
            const sourceLang = LANGUAGE_TO_NLLB[sourceLanguage] || 'eng_Latn';
            const targetLang = LANGUAGE_TO_NLLB[targetLanguage] || 'tam_Taml';

            const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
            const response = await fetch(`${API_URL}/translate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    text: text,
                    source_lang: sourceLang,
                    target_lang: targetLang
                })
            });

            if (response.ok) {
                const data = await response.json();
                translationCacheRef.current[cacheKey] = data.translated_text;
                setTranslatedCaption(data.translated_text);
                lastTranslatedTextRef.current = text;
            }
        } catch (err) {
            console.error('Translation error:', err);
        } finally {
            setIsTranslating(false);
        }
    };

    // Handle manual caption input (for demo purposes)
    const handleManualCaption = (e) => {
        const text = e.target.value;
        setCurrentCaption(text);

        // Debounce translation
        const timeoutId = setTimeout(() => {
            if (text.length > 2) {
                translateText(text);
            }
        }, 500);

        return () => clearTimeout(timeoutId);
    };

    return (
        <div className="w-full h-[80vh] bg-black rounded-3xl overflow-hidden shadow-2xl animate-fade-in relative flex flex-col">
            {/* Header */}
            <div className="bg-gray-900 text-white p-4 flex items-center justify-between z-10">
                <button
                    onClick={onBack}
                    className="flex items-center text-gray-300 hover:text-white transition-colors"
                >
                    <ArrowLeft size={20} className="mr-2" />
                    {t('flow.backToDashboard')}
                </button>

                <div className="flex items-center space-x-4">
                    <div className="flex items-center gap-2 text-sm">
                        {captionsAvailable ? (
                            <>
                                <Subtitles size={16} className="text-green-400" />
                                <span className="text-green-400">Captions Available</span>
                            </>
                        ) : (
                            <>
                                <AlertCircle size={16} className="text-yellow-400" />
                                <span className="text-yellow-400">No captions detected</span>
                            </>
                        )}
                    </div>

                    <span className="bg-brand-green px-3 py-1 rounded-full text-xs font-bold text-white uppercase tracking-wider">
                        {targetLanguage}
                    </span>
                </div>
            </div>

            {/* Video Container */}
            <div className="flex-1 relative bg-black">
                {isLoading && (
                    <div className="absolute inset-0 flex items-center justify-center bg-black/70 z-10">
                        <Loader2 size={48} className="animate-spin text-brand-green" />
                    </div>
                )}

                {error && (
                    <div className="absolute inset-0 flex items-center justify-center bg-black/70 z-10">
                        <div className="text-center text-white">
                            <AlertCircle size={48} className="mx-auto mb-4 text-red-400" />
                            <p>{error}</p>
                            <button
                                onClick={onBack}
                                className="mt-4 px-6 py-2 bg-brand-green hover:bg-brand-dark text-white rounded-xl"
                            >
                                Go Back
                            </button>
                        </div>
                    </div>
                )}

                {/* YouTube Player Container */}
                <div
                    ref={containerRef}
                    className="w-full h-full"
                    style={{ minHeight: '400px' }}
                />

                {/* Manual Caption Input (for testing translation) */}
                <div className="absolute bottom-24 left-4 right-4 z-20">
                    <div className="bg-gray-900/90 backdrop-blur-md rounded-xl p-4 border border-white/10">
                        <div className="flex items-center gap-2 mb-2">
                            <Languages size={16} className="text-brand-green" />
                            <span className="text-white text-sm font-medium">
                                Enter text to translate (YouTube captions unavailable via API)
                            </span>
                        </div>
                        <input
                            type="text"
                            placeholder="Type spoken text here to see translation..."
                            className="w-full bg-black/50 text-white px-4 py-2 rounded-lg border border-white/20 focus:border-brand-green focus:outline-none"
                            value={currentCaption}
                            onChange={handleManualCaption}
                        />
                    </div>
                </div>

                {/* Translation Display */}
                {translatedCaption && (
                    <div className="absolute bottom-4 left-4 right-4 z-20">
                        <div className="bg-black/80 backdrop-blur-md text-white px-6 py-3 rounded-xl text-center border border-white/10">
                            {isTranslating && (
                                <Loader2 size={16} className="inline-block mr-2 animate-spin" />
                            )}
                            <span className="text-lg font-medium">{translatedCaption}</span>
                        </div>
                    </div>
                )}
            </div>

            {/* Info Bar */}
            <div className="bg-gray-900 text-gray-400 text-center py-2 text-xs">
                <p>
                    ⚠️ YouTube audio cannot be captured directly. For full audio translation,
                    <button className="text-brand-green ml-1 hover:underline" onClick={onBack}>
                        upload a video file instead
                    </button>
                </p>
            </div>
        </div>
    );
};

export default YouTubeTranslationPlayer;
