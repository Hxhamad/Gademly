'use client';

import { useState, useRef, useEffect } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api, PersonalInfo, Experience, Education, ProfileResponse } from '@/lib/api';

interface ProfileFormProps {
  onSuccess?: () => void;
  onCancel?: () => void;
}

export function ProfileForm({ onSuccess, onCancel }: ProfileFormProps) {
  const queryClient = useQueryClient();
  const [formData, setFormData] = useState({
    name: '',
    first_name: '',
    last_name: '',
    email: '',
    phone: '',
    current_city: '',
    state: '',
    country: '',
    skills: '',
    target_roles: '',
    preferred_locations: '',
    workplace_remote: false,
    workplace_hybrid: false,
    workplace_onsite: false,
    linkedin_email: '',
    linkedin_password: '',
    is_default: false,
    experience_title: '',
    experience_company: '',
    experience_description: '',
    education_institution: '',
    resume_pdf_path: '',
  });
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const errorRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (error && errorRef.current) {
      errorRef.current.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }, [error]);

  const createMutation = useMutation({
    mutationFn: (data: any) => api.createProfile(data),
    onSuccess: (newProfile: ProfileResponse) => {
      queryClient.setQueryData<ProfileResponse[]>(['profiles'], (old) =>
        old ? [newProfile, ...old] : [newProfile]
      );
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      setIsSubmitting(false);
      onSuccess?.();
    },
    onError: (err: any) => {
      console.error('Profile creation error:', err);
      let errMsg = 'Profile creation failed';
      if (err.response?.data?.detail) {
        if (Array.isArray(err.response.data.detail)) {
          errMsg = err.response.data.detail.map((d: any) => `${d.loc.join('.')}: ${d.msg}`).join('\n');
        } else {
          errMsg = err.response.data.detail;
        }
      } else if (err.message) {
        errMsg = err.message;
      }
      setError(errMsg);
      setIsSubmitting(false);
    },
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsSubmitting(true);

    const personalInfo: PersonalInfo = {
      first_name: formData.first_name,
      last_name: formData.last_name,
      email: formData.email,
      phone: formData.phone,
      current_city: formData.current_city || undefined,
      state: formData.state || undefined,
      country: formData.country || undefined,
    };

    const skills = formData.skills
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);

    const target_roles = formData.target_roles
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);

    const preferred_locations = formData.preferred_locations
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);

    const workplace_types = [];
    if (formData.workplace_remote) workplace_types.push('remote');
    if (formData.workplace_hybrid) workplace_types.push('hybrid');
    if (formData.workplace_onsite) workplace_types.push('onsite');

    createMutation.mutate({
      name: formData.name,
      is_default: formData.is_default,
      personal_info: personalInfo,
      experience: formData.experience_title && formData.experience_company ? [{
        title: formData.experience_title,
        company: formData.experience_company,
        description: formData.experience_description
      }] : [],
      education: formData.education_institution ? [{
        institution: formData.education_institution
      }] : [],
      skills,
      target_roles,
      preferred_locations,
      workplace_types,
      certifications: [],
      resume_pdf_path: formData.resume_pdf_path,
      linkedin_email: formData.linkedin_email,
      linkedin_password_hash: formData.linkedin_password,
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6 max-h-[70vh] overflow-y-auto px-2">
      {error && (
        <div ref={errorRef} className="bg-red-900/30 border border-red-800 text-red-200 px-4 py-3 rounded-lg text-sm whitespace-pre-wrap">
          {error}
        </div>
      )}

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm text-[var(--text-secondary)] mb-2">Profile Name *</label>
          <input type="text" value={formData.name} onChange={(e) => setFormData({ ...formData, name: e.target.value })} className="input" placeholder="e.g. Senior Dev" required />
        </div>
        <div className="flex items-end pb-3">
          <input type="checkbox" id="is_default" checked={formData.is_default} onChange={(e) => setFormData({ ...formData, is_default: e.target.checked })} className="w-4 h-4 mr-2" />
          <label htmlFor="is_default" className="text-sm text-[var(--text-secondary)]">Set as default</label>
        </div>
      </div>

      <div className="border-t border-[var(--border)] pt-4">
        <h3 className="text-md font-semibold mb-4 text-white">Job Preferences</h3>
        <div className="space-y-4">
          <div>
            <label className="block text-sm text-[var(--text-secondary)] mb-2">Target Job Titles (comma-separated)</label>
            <input type="text" value={formData.target_roles} onChange={(e) => setFormData({ ...formData, target_roles: e.target.value })} className="input" placeholder="e.g. Teacher, Lecturer, Coordinator" />
          </div>
          <div>
            <label className="block text-sm text-[var(--text-secondary)] mb-2">Preferred Locations (comma-separated)</label>
            <input type="text" value={formData.preferred_locations} onChange={(e) => setFormData({ ...formData, preferred_locations: e.target.value })} className="input" placeholder="e.g. Riyadh, Jeddah, London" />
          </div>
          <div className="flex flex-wrap gap-6">
            <label className="flex items-center text-sm text-[var(--text-secondary)]">
              <input type="checkbox" checked={formData.workplace_remote} onChange={(e) => setFormData({ ...formData, workplace_remote: e.target.checked })} className="w-4 h-4 mr-2" />
              Remote
            </label>
            <label className="flex items-center text-sm text-[var(--text-secondary)]">
              <input type="checkbox" checked={formData.workplace_hybrid} onChange={(e) => setFormData({ ...formData, workplace_hybrid: e.target.checked })} className="w-4 h-4 mr-2" />
              Hybrid
            </label>
            <label className="flex items-center text-sm text-[var(--text-secondary)]">
              <input type="checkbox" checked={formData.workplace_onsite} onChange={(e) => setFormData({ ...formData, workplace_onsite: e.target.checked })} className="w-4 h-4 mr-2" />
              On-site
            </label>
          </div>
        </div>
      </div>

      <div className="border-t border-[var(--border)] pt-4">
        <h3 className="text-md font-semibold mb-4 text-white">Personal Information</h3>
        <div className="grid grid-cols-2 gap-4">
          <input type="text" value={formData.first_name} onChange={(e) => setFormData({ ...formData, first_name: e.target.value })} className="input" placeholder="First Name" required />
          <input type="text" value={formData.last_name} onChange={(e) => setFormData({ ...formData, last_name: e.target.value })} className="input" placeholder="Last Name" required />
          <input type="email" value={formData.email} onChange={(e) => setFormData({ ...formData, email: e.target.value })} className="input" placeholder="Email" required />
          <input type="tel" value={formData.phone} onChange={(e) => setFormData({ ...formData, phone: e.target.value })} className="input" placeholder="Phone" required />
        </div>
      </div>

      <div className="border-t border-[var(--border)] pt-4">
        <h3 className="text-md font-semibold mb-4 text-white">LinkedIn Credentials</h3>
        <div className="grid grid-cols-2 gap-4">
          <input type="email" value={formData.linkedin_email} onChange={(e) => setFormData({ ...formData, linkedin_email: e.target.value })} className="input" placeholder="LinkedIn Email" />
          <input type="password" value={formData.linkedin_password} onChange={(e) => setFormData({ ...formData, linkedin_password: e.target.value })} className="input" placeholder="LinkedIn Password" />
        </div>
      </div>

      <div className="border-t border-[var(--border)] pt-4">
        <h3 className="text-md font-semibold mb-4 text-white">Resume & Experience</h3>
        <div className="space-y-4">
          <input type="text" value={formData.resume_pdf_path} onChange={(e) => setFormData({ ...formData, resume_pdf_path: e.target.value })} className="input" placeholder="Full path to CV PDF (e.g. C:\Users\Downloads\cv.pdf)" />
          <div className="grid grid-cols-2 gap-4">
            <input type="text" value={formData.experience_title} onChange={(e) => setFormData({ ...formData, experience_title: e.target.value })} className="input" placeholder="Job Title" />
            <input type="text" value={formData.experience_company} onChange={(e) => setFormData({ ...formData, experience_company: e.target.value })} className="input" placeholder="Company Name" />
          </div>
          <textarea value={formData.experience_description} onChange={(e) => setFormData({ ...formData, experience_description: e.target.value })} className="input h-20" placeholder="Experience Description..." />
          <input type="text" value={formData.education_institution} onChange={(e) => setFormData({ ...formData, education_institution: e.target.value })} className="input" placeholder="Education Institution" />
          <input type="text" value={formData.skills} onChange={(e) => setFormData({ ...formData, skills: e.target.value })} className="input" placeholder="Skills (comma-separated)" />
        </div>
      </div>

      <div className="flex gap-3 pt-4 sticky bottom-0 bg-[var(--surface-elevated)] pb-2">
        <button type="submit" disabled={isSubmitting} className="btn btn-primary">
          {isSubmitting ? 'Saving...' : 'Save Profile'}
        </button>
        {onCancel && <button type="button" onClick={onCancel} className="btn btn-secondary">Cancel</button>}
      </div>
    </form>
  );
}
