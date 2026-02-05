/**
 * Firebase Configuration for EchoLive
 * ====================================
 * Firebase is now configured with your project credentials.
 */

import { initializeApp } from 'firebase/app';
import {
    getAuth,
    signInWithEmailAndPassword,
    createUserWithEmailAndPassword,
    signOut as firebaseSignOut,
    signInWithPopup,
    GoogleAuthProvider,
    onAuthStateChanged,
    updateProfile
} from 'firebase/auth';
import { getFirestore, collection, addDoc, getDocs, query, where, orderBy, limit } from 'firebase/firestore';

// Firebase configuration from environment variables
const firebaseConfig = {
    apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
    authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
    projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
    storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
    messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
    appId: import.meta.env.VITE_FIREBASE_APP_ID,
    measurementId: import.meta.env.VITE_FIREBASE_MEASUREMENT_ID
};

// Initialize Firebase
let app = null;
let auth = null;
let db = null;
let googleProvider = null;
let firebaseInitialized = false;

try {
    app = initializeApp(firebaseConfig);
    auth = getAuth(app);
    db = getFirestore(app);
    googleProvider = new GoogleAuthProvider();
    firebaseInitialized = true;
    console.log('✅ Firebase initialized successfully');
} catch (error) {
    console.error('❌ Firebase initialization failed:', error.message);
}

// Auth helper functions
export const firebaseAuth = {
    // Check if Firebase is available
    isAvailable: () => firebaseInitialized,

    // Sign in with email and password
    signIn: async (email, password) => {
        if (!auth) return { success: false, error: 'Firebase not initialized' };
        try {
            const userCredential = await signInWithEmailAndPassword(auth, email, password);
            return { success: true, user: userCredential.user };
        } catch (error) {
            return { success: false, error: error.message };
        }
    },

    // Sign up with email and password
    signUp: async (email, password, displayName) => {
        if (!auth) return { success: false, error: 'Firebase not initialized' };
        try {
            const userCredential = await createUserWithEmailAndPassword(auth, email, password);
            if (displayName) {
                await updateProfile(userCredential.user, { displayName });
            }
            return { success: true, user: userCredential.user };
        } catch (error) {
            return { success: false, error: error.message };
        }
    },

    // Sign in with Google
    signInWithGoogle: async () => {
        if (!auth || !googleProvider) {
            return { success: false, error: 'Google sign-in not available' };
        }
        try {
            const result = await signInWithPopup(auth, googleProvider);
            return { success: true, user: result.user };
        } catch (error) {
            return { success: false, error: error.message };
        }
    },

    // Sign out
    signOut: async () => {
        if (!auth) return { success: true };
        try {
            await firebaseSignOut(auth);
            return { success: true };
        } catch (error) {
            return { success: false, error: error.message };
        }
    },

    // Get current user
    getCurrentUser: () => auth?.currentUser || null,

    // Listen to auth state changes
    onAuthStateChange: (callback) => {
        if (!auth) {
            setTimeout(() => callback(null), 0);
            return () => { };
        }
        return onAuthStateChanged(auth, callback);
    },

    // Get ID token for backend authentication
    getIdToken: async () => {
        if (!auth?.currentUser) return null;
        try {
            return await auth.currentUser.getIdToken();
        } catch {
            return null;
        }
    }
};

// Firestore helper functions
export const firestoreDB = {
    isAvailable: () => firebaseInitialized && db !== null,

    // Log a translation
    logTranslation: async (userId, data) => {
        if (!db) return { success: false, error: 'Firestore not initialized' };
        try {
            const docRef = await addDoc(collection(db, 'translation_logs'), {
                userId,
                ...data,
                timestamp: new Date()
            });
            return { success: true, id: docRef.id };
        } catch (error) {
            return { success: false, error: error.message };
        }
    },

    // Get user's translation history
    getTranslationHistory: async (userId, maxResults = 50) => {
        if (!db) return { success: false, error: 'Firestore not initialized' };
        try {
            const q = query(
                collection(db, 'translation_logs'),
                where('userId', '==', userId),
                orderBy('timestamp', 'desc'),
                limit(maxResults)
            );
            const querySnapshot = await getDocs(q);
            const translations = [];
            querySnapshot.forEach((doc) => {
                translations.push({ id: doc.id, ...doc.data() });
            });
            return { success: true, translations };
        } catch (error) {
            return { success: false, error: error.message };
        }
    }
};

// Export Firebase instances
export { app, auth, db };
export default { firebaseAuth, firestoreDB, app, auth, db };
