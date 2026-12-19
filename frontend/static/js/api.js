/**
 * REST API Client with JWT Bearer auth and friendly error propagation.
 */

const TOKEN_KEY = "resumatch_token";
const USER_KEY = "resumatch_user";

function getToken() {
    return localStorage.getItem(TOKEN_KEY) || "";
}

function saveSession(token, user) {
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
}

function clearSession() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
}

function getSavedUser() {
    try {
        const raw = localStorage.getItem(USER_KEY);
        return raw ? JSON.parse(raw) : null;
    } catch {
        return null;
    }
}

async function apiRequest(endpoint, options = {}) {
    const headers = new Headers(options.headers || {});
    const token = getToken();
    if (token && !headers.has("Authorization")) {
        headers.set("Authorization", `Bearer ${token}`);
    }

    const response = await fetch(endpoint, { ...options, headers });
    let data = null;
    const text = await response.text();
    try {
        data = text ? JSON.parse(text) : null;
    } catch {
        data = { detail: "Received an invalid response from the server." };
    }

    if (!response.ok) {
        const err = new Error((data && data.detail) || `Request failed (${response.status}).`);
        err.status = response.status;
        throw err;
    }
    return data;
}

const API = {
    register: (name, email, password) =>
        apiRequest("/api/auth/register", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name, email, password }),
        }),
    login: (email, password) =>
        apiRequest("/api/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, password }),
        }),
    logout: () => apiRequest("/api/auth/logout", { method: "POST" }),
    me: () => apiRequest("/api/auth/me"),

    listMyResumes: () => apiRequest("/api/resume"),
    listSampleResumes: () => apiRequest("/api/resume/samples/list"),
    analyzeSampleResume: (filename) =>
        apiRequest(`/api/resume/samples/${encodeURIComponent(filename)}/analyze`, { method: "POST" }),
    getResumeAnalysis: (resumeId) => apiRequest(`/api/resume/${resumeId}/analysis`),
    deleteResume: (resumeId) => apiRequest(`/api/resume/${resumeId}`, { method: "DELETE" }),

    uploadResumeWithProgress: (file, onProgress) =>
        new Promise((resolve, reject) => {
            const xhr = new XMLHttpRequest();
            xhr.open("POST", "/api/resume/upload", true);
            const token = getToken();
            if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);

            xhr.upload.onprogress = (e) => {
                if (e.lengthComputable && typeof onProgress === "function") {
                    onProgress(Math.round((e.loaded / e.total) * 100));
                }
            };
            xhr.onload = () => {
                let parsed = null;
                try {
                    parsed = xhr.responseText ? JSON.parse(xhr.responseText) : null;
                } catch {
                    parsed = { detail: "Unexpected server response." };
                }
                if (xhr.status >= 200 && xhr.status < 300) {
                    resolve(parsed);
                } else {
                    const err = new Error((parsed && parsed.detail) || `Upload failed (${xhr.status}).`);
                    err.status = xhr.status;
                    reject(err);
                }
            };
            xhr.onerror = () => reject(new Error("Network error while uploading file. Please check that the server is running."));

            const formData = new FormData();
            formData.append("file", file);
            xhr.send(formData);
        }),

    getRecommendations: (resumeId, topN = 10) =>
        apiRequest(`/api/recommendations/${resumeId}?top_n=${topN}`),
    searchJobs: (params = {}) => {
        const clean = {};
        Object.entries(params).forEach(([k, v]) => {
            if (v !== undefined && v !== null && String(v).trim() !== "") clean[k] = v;
        });
        return apiRequest(`/api/jobs/search?${new URLSearchParams(clean).toString()}`);
    },
    getJobById: (id) => apiRequest(`/api/jobs/${id}`),
    getDashboardStats: (resumeId) => apiRequest(`/api/dashboard/stats/${resumeId}`),
};
