/**
 * LiveTranslationPlayer Component
 * 
 * Plays video with real-time audio translation via WebSocket connection
 * to the backend translation pipeline.
 * 
 * Pipeline: Audio → WebSocket → ASR → Translation → Captions Display
 */

import React, { useRef, useState, useEffect, useCallback } from 'react';
import { ArrowLeft, Volume2, VolumeX, Loader2, AlertCircle, CheckCircle } from 'lucide-react';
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

// Connection status enum
const ConnectionStatus = {
    DISCONNECTED: 'disconnected',
    CONNECTING: 'connecting',
    CONNECTED: 'connected',
    ERROR: 'error'
};

const LiveTranslationPlayer = ({
    videoSource,       // URL or object URL for video
    sourceLanguage = 'English',
    targetLanguage,
    onBack,
    isUploadedFile = false
}) => {
    const { t } = useTranslation();

    // Refs
    const videoRef = useRef(null);
    const audioContextRef = useRef(null);
    const mediaStreamSourceRef = useRef(null);
    const processorRef = useRef(null);
    const websocketRef = useRef(null);
    const audioBufferRef = useRef([]);

    // State
    const [connectionStatus, setConnectionStatus] = useState(ConnectionStatus.DISCONNECTED);
    const [captions, setCaptions] = useState([]);
    const [currentCaption, setCurrentCaption] = useState('');
    const [originalText, setOriginalText] = useState('');
    const [isPlaying, setIsPlaying] = useState(false);
    const [isMuted, setIsMuted] = useState(false);
    const [error, setError] = useState(null);

    // Get WebSocket URL
    const getWebSocketUrl = useCallback(() => {
        const baseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000';
        const wsUrl = baseUrl.replace('http', 'ws');
        const sourceLang = LANGUAGE_TO_NLLB[sourceLanguage] || 'eng_Latn';
        const targetLang = LANGUAGE_TO_NLLB[targetLanguage] || 'tam_Taml';
        return `${wsUrl}/api/ws/live-captioning?source_lang=${sourceLang}&target_lang=${targetLang}`;
    }, [sourceLanguage, targetLanguage]);

    // Connect to WebSocket
    const connectWebSocket = useCallback(() => {
        if (websocketRef.current?.readyState === WebSocket.OPEN) {
            return;
        }

        setConnectionStatus(ConnectionStatus.CONNECTING);
        setError(null);

        const wsUrl = getWebSocketUrl();
        console.log('Connecting to WebSocket:', wsUrl);

        const ws = new WebSocket(wsUrl);

        ws.onopen = () => {
            console.log('WebSocket connected');
            setConnectionStatus(ConnectionStatus.CONNECTED);
        };

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                if (data.type === 'caption') {
                    setOriginalText(data.original_text || '');
                    setCurrentCaption(data.translated_text || '');

                    // Add to caption history
                    if (data.translated_text) {
                        setCaptions(prev => [
                            ...prev.slice(-10), // Keep last 10 captions
                            {
                                original: data.original_text,
                                translated: data.translated_text,
                                timestamp: data.timestamp
                            }
                        ]);
                    }
                }
            } catch (e) {
                console.error('Failed to parse WebSocket message:', e);
            }
        };

        ws.onerror = (err) => {
            console.error('WebSocket error:', err);
            setConnectionStatus(ConnectionStatus.ERROR);
            setError('Failed to connect to translation server');
        };

        ws.onclose = () => {
            console.log('WebSocket closed');
            setConnectionStatus(ConnectionStatus.DISCONNECTED);
        };

        websocketRef.current = ws;
    }, [getWebSocketUrl]);

    // Disconnect WebSocket
    const disconnectWebSocket = useCallback(() => {
        if (websocketRef.current) {
            websocketRef.current.close();
            websocketRef.current = null;
        }
    }, []);

    // Setup audio capture for uploaded videos
    const setupAudioCapture = useCallback(async () => {
        if (!videoRef.current || !isUploadedFile) return;

        try {
            // Create audio context
            const AudioContext = window.AudioContext || window.webkitAudioContext;
            audioContextRef.current = new AudioContext({ sampleRate: 16000 });

            // Create media element source from video
            const video = videoRef.current;

            // We need to capture the audio from the video
            // This requires the video to be from the same origin or CORS-enabled
            const stream = video.captureStream ? video.captureStream() : video.mozCaptureStream();
            const audioTrack = stream.getAudioTracks()[0];

            if (!audioTrack) {
                console.warn('No audio track found in video');
                return;
            }

            const audioStream = new MediaStream([audioTrack]);
            mediaStreamSourceRef.current = audioContextRef.current.createMediaStreamSource(audioStream);

            // Create script processor for audio capture
            // Using 4096 buffer size for ~256ms chunks at 16kHz
            const bufferSize = 4096;
            processorRef.current = audioContextRef.current.createScriptProcessor(bufferSize, 1, 1);

            processorRef.current.onaudioprocess = (event) => {
                if (websocketRef.current?.readyState === WebSocket.OPEN) {
                    const inputData = event.inputBuffer.getChannelData(0);

                    // Convert float32 to int16
                    const int16Data = new Int16Array(inputData.length);
                    for (let i = 0; i < inputData.length; i++) {
                        const s = Math.max(-1, Math.min(1, inputData[i]));
                        int16Data[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
                    }

                    // Send audio data to WebSocket
                    websocketRef.current.send(int16Data.buffer);
                }
            };

            // Connect nodes
            mediaStreamSourceRef.current.connect(processorRef.current);
            processorRef.current.connect(audioContextRef.current.destination);

            console.log('Audio capture setup complete');
        } catch (err) {
            console.error('Failed to setup audio capture:', err);
            setError('Failed to capture audio from video. Try uploading a different video.');
        }
    }, [isUploadedFile]);

    // Cleanup audio capture
    const cleanupAudioCapture = useCallback(() => {
        if (processorRef.current) {
            processorRef.current.disconnect();
            processorRef.current = null;
        }
        if (mediaStreamSourceRef.current) {
            mediaStreamSourceRef.current.disconnect();
            mediaStreamSourceRef.current = null;
        }
        if (audioContextRef.current) {
            audioContextRef.current.close();
            audioContextRef.current = null;
        }
    }, []);

    // Handle video play
    const handleVideoPlay = useCallback(() => {
        setIsPlaying(true);
        connectWebSocket();
        setupAudioCapture();
    }, [connectWebSocket, setupAudioCapture]);

    // Handle video pause
    const handleVideoPause = useCallback(() => {
        setIsPlaying(false);
    }, []);

    // Handle video ended
    const handleVideoEnded = useCallback(() => {
        setIsPlaying(false);
        disconnectWebSocket();
        cleanupAudioCapture();
    }, [disconnectWebSocket, cleanupAudioCapture]);

    // Toggle mute
    const toggleMute = useCallback(() => {
        if (videoRef.current) {
            videoRef.current.muted = !videoRef.current.muted;
            setIsMuted(videoRef.current.muted);
        }
    }, []);

    // Cleanup on unmount
    useEffect(() => {
        return () => {
            disconnectWebSocket();
            cleanupAudioCapture();
        };
    }, [disconnectWebSocket, cleanupAudioCapture]);

    // Connection status indicator
    const StatusIndicator = () => {
        const statusConfig = {
            [ConnectionStatus.DISCONNECTED]: { icon: AlertCircle, color: 'text-gray-400', text: t('player.disconnected') || 'Disconnected' },
            [ConnectionStatus.CONNECTING]: { icon: Loader2, color: 'text-yellow-400 animate-spin', text: t('player.connecting') || 'Connecting...' },
            [ConnectionStatus.CONNECTED]: { icon: CheckCircle, color: 'text-green-400', text: t('player.connected') || 'Connected' },
            [ConnectionStatus.ERROR]: { icon: AlertCircle, color: 'text-red-400', text: t('player.error') || 'Error' }
        };

        const config = statusConfig[connectionStatus];
        const Icon = config.icon;

        return (
            <div className="flex items-center gap-2 text-sm">
                <Icon size={16} className={config.color} />
                <span className="text-white/80">{config.text}</span>
            </div>
        );
    };

    return (
        <div className="w-full h-[80vh] bg-black rounded-3xl overflow-hidden shadow-2xl animate-fade-in relative flex flex-col">
            {/* Player Header */}
            <div className="bg-gray-900 text-white p-4 flex items-center justify-between z-10">
                <button
                    onClick={onBack}
                    className="flex items-center text-gray-300 hover:text-white transition-colors"
                >
                    <ArrowLeft size={20} className="mr-2" />
                    {t('flow.backToDashboard')}
                </button>

                <div className="flex items-center space-x-4">
                    <StatusIndicator />

                    <button
                        onClick={toggleMute}
                        className="p-2 rounded-full hover:bg-white/10 transition-colors"
                    >
                        {isMuted ? <VolumeX size={20} /> : <Volume2 size={20} />}
                    </button>

                    <span className="bg-brand-green px-3 py-1 rounded-full text-xs font-bold text-white uppercase tracking-wider">
                        {t('flow.translationActive')}
                    </span>
                </div>
            </div>

            {/* Video Area */}
            <div className="flex-1 flex items-center justify-center bg-black relative">
                <video
                    ref={videoRef}
                    src={videoSource}
                    controls
                    autoPlay
                    onPlay={handleVideoPlay}
                    onPause={handleVideoPause}
                    onEnded={handleVideoEnded}
                    className="w-full h-full max-h-full object-contain"
                />

                {/* Caption Overlay */}
                <div className="absolute bottom-20 left-0 right-0 px-8">
                    {/* Original Text (smaller, above) */}
                    {originalText && (
                        <div className="text-center mb-2">
                            <span className="bg-black/50 text-white/70 px-4 py-1 rounded-lg text-sm inline-block">
                                {originalText}
                            </span>
                        </div>
                    )}

                    {/* Translated Caption (larger, main) */}
                    {currentCaption && (
                        <div className="text-center">
                            <span className="bg-black/80 backdrop-blur-md text-white px-6 py-3 rounded-xl text-xl font-medium inline-block shadow-lg border border-white/10">
                                {currentCaption}
                            </span>
                        </div>
                    )}
                </div>

                {/* Status Overlay - shown when connecting or error */}
                {(connectionStatus === ConnectionStatus.CONNECTING || connectionStatus === ConnectionStatus.ERROR) && (
                    <div className="absolute inset-0 flex items-center justify-center bg-black/50">
                        <div className="bg-gray-900/90 backdrop-blur-md text-white px-8 py-6 rounded-2xl text-center">
                            {connectionStatus === ConnectionStatus.CONNECTING ? (
                                <>
                                    <Loader2 size={48} className="mx-auto mb-4 animate-spin text-brand-green" />
                                    <p className="text-lg">{t('player.connectingToServer') || 'Connecting to translation server...'}</p>
                                </>
                            ) : (
                                <>
                                    <AlertCircle size={48} className="mx-auto mb-4 text-red-400" />
                                    <p className="text-lg mb-4">{error || 'Connection failed'}</p>
                                    <button
                                        onClick={connectWebSocket}
                                        className="px-6 py-2 bg-brand-green hover:bg-brand-dark text-white rounded-xl font-medium transition-colors"
                                    >
                                        {t('player.retry') || 'Retry Connection'}
                                    </button>
                                </>
                            )}
                        </div>
                    </div>
                )}

                {/* Caption history indicator */}
                {isPlaying && connectionStatus === ConnectionStatus.CONNECTED && !currentCaption && (
                    <div className="absolute bottom-10 left-1/2 transform -translate-x-1/2 bg-black/70 backdrop-blur-md text-white px-6 py-3 rounded-full text-lg animate-pulse border border-white/10">
                        <span className="flex items-center">
                            <div className="w-2 h-2 bg-green-500 rounded-full mr-3 animate-pulse"></div>
                            {t('flow.generatingCaptions', { language: targetLanguage })}
                        </span>
                    </div>
                )}
            </div>
        </div>
    );
};

export default LiveTranslationPlayer;
