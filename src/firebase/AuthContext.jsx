/**
 * Authentication Context
 * =======================
 * Provides authentication state management using Firebase.
 */

import React, { createContext, useContext, useState, useEffect } from 'react';
import { firebaseAuth } from './config';
import { authAPI, storage } from '../api';

// Create Auth Context
const AuthContext = createContext(null);

// Auth Provider Component
export function AuthProvider({ children }) {
    const [user, setUser] = useState(null);
    const [loading, setLoading] = useState(true);
    const [authMode, setAuthMode] = useState('local'); // 'firebase' or 'local'

    // Initialize auth state
    useEffect(() => {
        // First check local storage for backend auth
        const storedUser = storage.getUser();
        const token = storage.getToken();

        if (storedUser && token) {
            setUser(storedUser);
            setAuthMode('local');
            setLoading(false);
            return;
        }

        // Then check Firebase auth state
        const unsubscribe = firebaseAuth.onAuthStateChange((firebaseUser) => {
            if (firebaseUser) {
                const userData = {
                    id: firebaseUser.uid,
                    email: firebaseUser.email,
                    name: firebaseUser.displayName || 'User',
                    avatar_url: firebaseUser.photoURL,
                    provider: 'firebase'
                };
                setUser(userData);
                setAuthMode('firebase');
                storage.setUser(userData);
            }
            setLoading(false);
        });

        return () => unsubscribe();
    }, []);

    // Sign in with email/password (uses local backend)
    const signIn = async (email, password) => {
        try {
            const response = await authAPI.login(email, password);
            setUser(response.user);
            setAuthMode('local');
            return { success: true, user: response.user };
        } catch (error) {
            return { success: false, error: error.message };
        }
    };

    // Sign up with email/password (uses local backend)
    const signUp = async (userData) => {
        try {
            const response = await authAPI.register(userData);
            setUser(response.user);
            setAuthMode('local');
            return { success: true, user: response.user };
        } catch (error) {
            return { success: false, error: error.message };
        }
    };

    // Sign in with Google (uses Firebase)
    const signInWithGoogle = async () => {
        const result = await firebaseAuth.signInWithGoogle();
        if (result.success) {
            const firebaseUser = result.user;
            const userData = {
                id: firebaseUser.uid,
                email: firebaseUser.email,
                name: firebaseUser.displayName || 'User',
                avatar_url: firebaseUser.photoURL,
                provider: 'firebase'
            };
            setUser(userData);
            setAuthMode('firebase');
            storage.setUser(userData);

            // Get Firebase ID token for backend requests
            const token = await firebaseAuth.getIdToken();
            if (token) {
                storage.setToken(token);
            }
        }
        return result;
    };

    // Sign out
    const signOut = async () => {
        if (authMode === 'firebase') {
            await firebaseAuth.signOut();
        }
        authAPI.logout();
        setUser(null);
        setAuthMode('local');
    };

    // Get auth token for API requests
    const getToken = async () => {
        if (authMode === 'firebase') {
            return await firebaseAuth.getIdToken();
        }
        return storage.getToken();
    };

    const value = {
        user,
        loading,
        authMode,
        isAuthenticated: !!user,
        isFirebaseAvailable: firebaseAuth.isAvailable(),
        signIn,
        signUp,
        signInWithGoogle,
        signOut,
        getToken
    };

    return (
        <AuthContext.Provider value={value}>
            {children}
        </AuthContext.Provider>
    );
}

// Custom hook to use auth context
export function useAuth() {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error('useAuth must be used within an AuthProvider');
    }
    return context;
}

export default AuthContext;
