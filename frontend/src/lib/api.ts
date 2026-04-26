const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8002';

interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

interface UserResponse {
  id: string;
  email: string;
  full_name: string;
  tenant_id: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

interface ProfileResponse {
  id: string;
  tenant_id: string;
  name: string;
  is_default: boolean;
  is_active: boolean;
  personal_info: PersonalInfo;
  experience: Experience[];
  education: Education[];
  skills: string[];
  certifications: string[];
  resume_variants: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

interface PersonalInfo {
  first_name: string;
  middle_name?: string;
  last_name: string;
  email: string;
  phone: string;
  current_city?: string;
  state?: string;
  country?: string;
  zipcode?: string;
}

interface Experience {
  title: string;
  company: string;
  location?: string;
  start_date?: string;
  end_date?: string;
  description?: string;
  currently_working: boolean;
}

interface Education {
  institution: string;
  degree?: string;
  field_of_study?: string;
  graduation_year?: string;
}

interface BlueprintResponse {
  id: string;
  tenant_id: string;
  name: string;
  platform: string;
  platform_url_pattern: string;
  profile_id?: string;
  version: number;
  status: 'draft' | 'validating' | 'active' | 'deprecated';
  execution_plan: Record<string, unknown>;
  is_validated: boolean;
  validation_errors?: string[];
  execution_count: number;
  success_count: number;
  failure_count: number;
  created_at: string;
  updated_at: string;
}

interface ProfileUpdate {
  name?: string;
  is_default?: boolean;
  is_active?: boolean;
  personal_info?: PersonalInfo;
  experience?: Experience[];
  education?: Education[];
  skills?: string[];
  certifications?: string[];
}

interface BlueprintUpdate {
  name?: string;
  status?: 'draft' | 'validating' | 'active' | 'deprecated';
  execution_plan?: Record<string, unknown>;
  is_validated?: boolean;
}

interface ApplicationResponse {
  id: string;
  tenant_id: string;
  profile_id: string;
  job_id?: string;
  blueprint_id?: string;
  status: string;
  error_message?: string;
  application_url?: string;
  resume_used?: string;
  created_at: string;
  updated_at: string;
}

class ApiClient {
  private baseUrl: string;
  private accessToken: string | null = null;

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
    if (typeof window !== 'undefined') {
      this.accessToken = localStorage.getItem('access_token');
    }
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...(options.headers as Record<string, string>),
    };

    const token = (typeof window !== 'undefined')
      ? localStorage.getItem('access_token')
      : this.accessToken;
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(`${this.baseUrl}${endpoint}`, {
      ...options,
      headers,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Request failed' }));
      let message: string;
      if (Array.isArray(error.detail)) {
        // FastAPI 422 returns a list of {loc, msg, type, ...}
        message = error.detail
          .map((e: { loc?: (string | number)[]; msg?: string; message?: string }) => {
            const field = Array.isArray(e.loc) ? e.loc.filter((p) => p !== 'body').join('.') : '';
            const msg = e.msg || e.message || JSON.stringify(e);
            return field ? `${field}: ${msg}` : msg;
          })
          .join('; ');
      } else if (typeof error.detail === 'string') {
        message = error.detail;
      } else if (error.detail) {
        message = JSON.stringify(error.detail);
      } else {
        message = `HTTP ${response.status}`;
      }
      throw new Error(message);
    }

    if (response.status === 204) {
      return {} as T;
    }

    return response.json();
  }

  setToken(token: string | null) {
    this.accessToken = token;
    if (typeof window !== 'undefined') {
      if (token) {
        localStorage.setItem('access_token', token);
      } else {
        localStorage.removeItem('access_token');
      }
    }
  }

  // Auth endpoints
  async register(email: string, password: string, fullName: string): Promise<UserResponse> {
    return this.request('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password, full_name: fullName }),
    });
  }

  async login(email: string, password: string): Promise<TokenResponse> {
    const response = await this.request<TokenResponse>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    this.setToken(response.access_token);
    return response;
  }

  async getMe(): Promise<UserResponse> {
    return this.request('/api/auth/me');
  }

  logout() {
    this.setToken(null);
  }

  isAuthenticated(): boolean {
    return !!this.accessToken;
  }

  // Profile endpoints
  async getProfiles(): Promise<ProfileResponse[]> {
    return this.request('/api/profiles');
  }

  async getProfile(id: string): Promise<ProfileResponse> {
    return this.request(`/api/profiles/${id}`);
  }

  async createProfile(data: {
    name: string;
    is_default?: boolean;
    personal_info: PersonalInfo;
    experience?: Experience[];
    education?: Education[];
    skills?: string[];
  }): Promise<ProfileResponse> {
    return this.request('/api/profiles', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  // Blueprint endpoints
  async getBlueprints(platform?: string): Promise<BlueprintResponse[]> {
    const params = platform ? `?platform=${platform}` : '';
    return this.request<BlueprintResponse[]>(`/api/blueprints${params}`);
  }

  async getBlueprint(id: string): Promise<BlueprintResponse> {
    return this.request<BlueprintResponse>(`/api/blueprints/${id}`);
  }

  async createBlueprint(data: {
    name: string;
    platform: string;
    platform_url_pattern: string;
    profile_id?: string;
    execution_plan?: Record<string, unknown>;
  }): Promise<BlueprintResponse> {
    return this.request<BlueprintResponse>('/api/blueprints', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async updateBlueprint(id: string, data: BlueprintUpdate): Promise<BlueprintResponse> {
    return this.request<BlueprintResponse>(`/api/blueprints/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  }

  async compileBlueprint(data: {
    platform: string;
    platform_url: string;
    profile_id: string;
    dom_snapshot: string;
  }): Promise<BlueprintResponse> {
    return this.request<BlueprintResponse>('/api/blueprints/compile', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async validateBlueprint(id: string): Promise<void> {
    await this.request(`/api/blueprints/${id}/validate`, { method: 'POST' });
  }

  // Profile update/delete
  async updateProfile(id: string, data: ProfileUpdate): Promise<ProfileResponse> {
    return this.request<ProfileResponse>(`/api/profiles/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  }

  async deleteProfile(id: string): Promise<void> {
    await this.request(`/api/profiles/${id}`, { method: 'DELETE' });
  }

  // Application endpoints
  async getApplications(status?: string): Promise<ApplicationResponse[]> {
    const params = status ? `?status=${status}` : '';
    return this.request<ApplicationResponse[]>(`/api/applications${params}`);
  }

  async getApplication(id: string): Promise<ApplicationResponse> {
    return this.request<ApplicationResponse>(`/api/applications/${id}`);
  }

  // LinkedIn auto-apply endpoints
  async startLinkedInApply(searches: { keywords: string; location?: string }[], profileId: string): Promise<{ session_id: string; status: string }> {
    return this.request(`/api/linkedin/start?profile_id=${encodeURIComponent(profileId)}`, {
      method: 'POST',
      body: JSON.stringify(searches),
    });
  }

  async submitLinkedInVerification(sessionId: string, code: string): Promise<{ status: string }> {
    return this.request(`/api/linkedin/verification?session_id=${sessionId}&code=${code}`, {
      method: 'POST',
    });
  }

  async stopLinkedInApply(sessionId: string): Promise<{ status: string }> {
    return this.request(`/api/linkedin/stop/${sessionId}`, {
      method: 'POST',
    });
  }

  async getLinkedInStatus(sessionId: string): Promise<{
    session_id: string;
    status: string;
    message: string;
    applied_count: number;
    current_search?: string;
    error?: string;
    needs_verification: boolean;
  }> {
    return this.request(`/api/linkedin/status/${sessionId}`);
  }
}

export const api = new ApiClient(API_BASE);
export type {
  UserResponse,
  ProfileResponse,
  ProfileUpdate,
  TokenResponse,
  PersonalInfo,
  Experience,
  Education,
  BlueprintResponse,
  BlueprintUpdate,
  ApplicationResponse,
};
