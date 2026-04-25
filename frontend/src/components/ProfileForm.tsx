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
    is_default: false,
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
    mutationFn: (data: {
      name: string;
      is_default: boolean;
      personal_info: PersonalInfo;
      experience: any[];
      education: any[];
      skills: string[];
      certifications: string[];
    }) => api.createProfile(data),
    onSuccess: (newProfile: ProfileResponse) => {
      // Optimistically add new profile to the cache so it shows up immediately
      queryClient.setQueryData<ProfileResponse[]>(['profiles'], (old) =>
        old ? [newProfile, ...old] : [newProfile]
      );
      // Then invalidate/refetch to reconcile with server truth
      queryClient.invalidateQueries({ queryKey: ['profiles'] });
      queryClient.refetchQueries({ queryKey: ['profiles'] });
      setIsSubmitting(false);
      onSuccess?.();
    },
    onError: (err: Error) => {
      console.error('Profile creation failed:', err);
      setError(err.message || 'Profile creation failed');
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

    createMutation.mutate({
      name: formData.name,
      is_default: formData.is_default,
      personal_info: personalInfo,
      experience: [],
      education: [],
      skills,
      certifications: [],
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {error && (
        <div
          ref={errorRef}
          role="alert"
          className="profile-form-error bg-red-900/30 border border-red-800 text-red-200 px-4 py-3 rounded-lg text-sm whitespace-pre-wrap"
        >
          <strong className="font-semibold">Error:</strong> {error}
        </div>
      )}

      <div>
        <label className="block text-sm text-[var(--text-secondary)] mb-2">
          Profile Name *
        </label>
        <input
          type="text"
          value={formData.name}
          onChange={(e) => setFormData({ ...formData, name: e.target.value })}
          className="input"
          placeholder="e.g., Software Engineer Profile"
          required
        />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm text-[var(--text-secondary)] mb-2">
            First Name *
          </label>
          <input
            type="text"
            value={formData.first_name}
            onChange={(e) => setFormData({ ...formData, first_name: e.target.value })}
            className="input"
            placeholder="John"
            required
          />
        </div>
        <div>
          <label className="block text-sm text-[var(--text-secondary)] mb-2">
            Last Name *
          </label>
          <input
            type="text"
            value={formData.last_name}
            onChange={(e) => setFormData({ ...formData, last_name: e.target.value })}
            className="input"
            placeholder="Doe"
            required
          />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm text-[var(--text-secondary)] mb-2">
            Email *
          </label>
          <input
            type="email"
            value={formData.email}
            onChange={(e) => setFormData({ ...formData, email: e.target.value })}
            className="input"
            placeholder="john@example.com"
            required
          />
        </div>
        <div>
          <label className="block text-sm text-[var(--text-secondary)] mb-2">
            Phone *
          </label>
          <input
            type="tel"
            value={formData.phone}
            onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
            className="input"
            placeholder="+1 234 567 8900"
            required
          />
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4">
        <div>
          <label className="block text-sm text-[var(--text-secondary)] mb-2">
            City
          </label>
          <input
            type="text"
            value={formData.current_city}
            onChange={(e) => setFormData({ ...formData, current_city: e.target.value })}
            className="input"
            placeholder="San Francisco"
          />
        </div>
        <div>
          <label className="block text-sm text-[var(--text-secondary)] mb-2">
            State
          </label>
          <input
            type="text"
            value={formData.state}
            onChange={(e) => setFormData({ ...formData, state: e.target.value })}
            className="input"
            placeholder="CA"
          />
        </div>
        <div>
          <label className="block text-sm text-[var(--text-secondary)] mb-2">
            Country
          </label>
          <input
            type="text"
            value={formData.country}
            onChange={(e) => setFormData({ ...formData, country: e.target.value })}
            className="input"
            placeholder="USA"
          />
        </div>
      </div>

      <div>
        <label className="block text-sm text-[var(--text-secondary)] mb-2">
          Skills (comma-separated)
        </label>
        <input
          type="text"
          value={formData.skills}
          onChange={(e) => setFormData({ ...formData, skills: e.target.value })}
          className="input"
          placeholder="Python, JavaScript, SQL, AWS"
        />
      </div>

      <div className="flex items-center gap-2">
        <input
          type="checkbox"
          id="is_default"
          checked={formData.is_default}
          onChange={(e) => setFormData({ ...formData, is_default: e.target.checked })}
          className="w-4 h-4 rounded border-[var(--border)] bg-[var(--surface-elevated)]"
        />
        <label htmlFor="is_default" className="text-sm text-[var(--text-secondary)]">
          Set as default profile
        </label>
      </div>

      <div className="flex gap-3 pt-4">
        <button
          type="submit"
          disabled={isSubmitting}
          className="btn btn-primary disabled:opacity-50"
        >
          {isSubmitting ? 'Creating...' : 'Create Profile'}
        </button>
        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            className="btn btn-secondary"
          >
            Cancel
          </button>
        )}
      </div>
    </form>
  );
}
