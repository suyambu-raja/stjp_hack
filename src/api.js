// API Configuration and Services for EchoLive Frontend

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Token storage helpers
const TOKEN_KEY = 'echolive_token';
const USER_KEY = 'echolive_user';

export const storage = {
    getToken: () => localStorage.getItem(TOKEN_KEY),
    setToken: (token) => localStorage.setItem(TOKEN_KEY, token),
    removeToken: () => localStorage.removeItem(TOKEN_KEY),
    getUser: () => {
        const user = localStorage.getItem(USER_KEY);
        return user ? JSON.parse(user) : null;
    },
    setUser: (user) => localStorage.setItem(USER_KEY, JSON.stringify(user)),
    removeUser: () => localStorage.removeItem(USER_KEY),
    clear: () => {
        localStorage.removeItem(TOKEN_KEY);
        localStorage.removeItem(USER_KEY);
    }
};

// API request helper with authentication
async function apiRequest(endpoint, options = {}) {
    const token = storage.getToken();

    const headers = {
        'Content-Type': 'application/json',
        ...options.headers,
    };

    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers,
    });

    if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'An error occurred' }));
        throw new Error(error.detail || 'Request failed');
    }

    return response.json();
}

// Authentication API
export const authAPI = {
    // Register a new user
    register: async (userData) => {
        const response = await apiRequest('/api/auth/register', {
            method: 'POST',
            body: JSON.stringify({
                email: userData.email,
                name: userData.fullName,
                mobile: userData.mobile || null,
                password: userData.password,
                confirm_password: userData.confirmPassword
            }),
        });

        // Store token and user data
        storage.setToken(response.access_token);
        storage.setUser(response.user);

        return response;
    },

    // Login user
    login: async (email, password) => {
        const response = await apiRequest('/api/auth/login', {
            method: 'POST',
            body: JSON.stringify({ email, password }),
        });

        // Store token and user data
        storage.setToken(response.access_token);
        storage.setUser(response.user);

        return response;
    },

    // Logout user
    logout: () => {
        storage.clear();
    },

    // Get current user profile
    getProfile: async () => {
        return apiRequest('/api/auth/me');
    },

    // Update user profile
    updateProfile: async (updateData) => {
        const response = await apiRequest('/api/auth/me', {
            method: 'PUT',
            body: JSON.stringify(updateData),
        });

        // Update stored user data
        storage.setUser(response);

        return response;
    },

    // Verify token validity
    verifyToken: async () => {
        try {
            const response = await apiRequest('/api/auth/verify');
            return response.valid;
        } catch {
            storage.clear();
            return false;
        }
    },

    // Check if user is authenticated
    isAuthenticated: () => {
        return !!storage.getToken();
    },

    // Get stored user
    getCurrentUser: () => {
        return storage.getUser();
    }
};

// Chat API
export const chatAPI = {
    sendMessage: async (content, lang = 'en') => {
        return apiRequest('/api/chat', {
            method: 'POST',
            body: JSON.stringify({ content, lang }),
        });
    },

    translate: async (text, targetLang, sourceLang = 'auto') => {
        return apiRequest('/api/translate', {
            method: 'POST',
            body: JSON.stringify({
                text,
                target_lang: targetLang,
                source_lang: sourceLang
            }),
        });
    },

    polish: async (text) => {
        return apiRequest(`/api/polish?text=${encodeURIComponent(text)}`, {
            method: 'POST',
        });
    },

    summarize: async (transcript) => {
        return apiRequest(`/api/summarize?transcript=${encodeURIComponent(transcript)}`, {
            method: 'POST',
        });
    }
};

// Health check API
export const healthAPI = {
    check: async () => {
        return apiRequest('/api/health');
    },

    status: async () => {
        return apiRequest('/api/status');
    }
};

export default {
    auth: authAPI,
    chat: chatAPI,
    health: healthAPI,
    storage
};
