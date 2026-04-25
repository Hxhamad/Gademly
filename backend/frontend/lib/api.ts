import axios from "axios";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("access_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

// Handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      if (typeof window !== "undefined") {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authApi = {
  login: (email: string, password: string) =>
    api.post("/api/auth/login", { email, password }),

  register: (data: {
    email: string;
    password: string;
    full_name: string;
    tenant_name?: string;
  }) => api.post("/api/auth/register", data),

  getMe: () => api.get("/api/auth/me"),
};

// Profiles API
export const profilesApi = {
  list: () => api.get("/api/profiles"),

  get: (id: string) => api.get(`/api/profiles/${id}`),

  create: (data: {
    name: string;
    personal_info: Record<string, unknown>;
    experience?: Record<string, unknown>[];
    education?: Record<string, unknown>[];
    skills?: string[];
    certifications?: string[];
    is_default?: boolean;
  }) => api.post("/api/profiles", data),

  update: (id: string, data: Record<string, unknown>) =>
    api.patch(`/api/profiles/${id}`, data),

  delete: (id: string) => api.delete(`/api/profiles/${id}`),
};

// Blueprints API
export const blueprintsApi = {
  list: (params?: { platform?: string; status?: string }) =>
    api.get("/api/blueprints", { params }),

  get: (id: string) => api.get(`/api/blueprints/${id}`),

  create: (data: {
    name: string;
    platform: string;
    platform_url_pattern: string;
    profile_id?: string;
    execution_plan?: Record<string, unknown>;
  }) => api.post("/api/blueprints", data),

  compile: (data: {
    platform: string;
    platform_url: string;
    profile_id: string;
    dom_snapshot: string;
  }) => api.post("/api/blueprints/compile", data),

  validate: (id: string) => api.post(`/api/blueprints/${id}/validate`),
};
