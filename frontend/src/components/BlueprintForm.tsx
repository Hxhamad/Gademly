'use client';

import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';

interface BlueprintFormProps {
  onSuccess?: () => void;
  onCancel?: () => void;
}

const PLATFORMS = [
  { value: 'linkedin', label: 'LinkedIn' },
  { value: 'indeed', label: 'Indeed' },
  { value: 'glassdoor', label: 'Glassdoor' },
  { value: 'monster', label: 'Monster' },
  { value: 'ziprecruiter', label: 'ZipRecruiter' },
  { value: 'custom', label: 'Custom URL' },
];

export function BlueprintForm({ onSuccess, onCancel }: BlueprintFormProps) {
  const queryClient = useQueryClient();
  const [formData, setFormData] = useState({
    name: '',
    platform: 'linkedin',
    platform_url_pattern: '',
    profile_id: '',
  });
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const { data: profiles } = useQuery({
    queryKey: ['profiles'],
    queryFn: api.getProfiles,
  });

  const createMutation = useMutation({
    mutationFn: (data: {
      name: string;
      platform: string;
      platform_url_pattern: string;
      profile_id?: string;
      execution_plan?: Record<string, unknown>;
    }) => api.createBlueprint(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['blueprints'] });
      onSuccess?.();
    },
    onError: (err: Error) => {
      setError(err.message);
      setIsSubmitting(false);
    },
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsSubmitting(true);

    createMutation.mutate({
      name: formData.name,
      platform: formData.platform,
      platform_url_pattern: formData.platform_url_pattern || `https://*.{platform}.com/*`,
      profile_id: formData.profile_id || undefined,
      execution_plan: {},
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {error && (
        <div className="bg-red-900/30 border border-red-800 text-red-200 px-4 py-3 rounded-lg text-sm">
          {error}
        </div>
      )}

      <div>
        <label className="block text-sm text-[var(--text-secondary)] mb-2">
          Blueprint Name *
        </label>
        <input
          type="text"
          value={formData.name}
          onChange={(e) => setFormData({ ...formData, name: e.target.value })}
          className="input"
          placeholder="e.g., LinkedIn Software Engineer"
          required
        />
      </div>

      <div>
        <label className="block text-sm text-[var(--text-secondary)] mb-2">
          Platform *
        </label>
        <select
          value={formData.platform}
          onChange={(e) => setFormData({ ...formData, platform: e.target.value })}
          className="input"
        >
          {PLATFORMS.map((p) => (
            <option key={p.value} value={p.value}>
              {p.label}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label className="block text-sm text-[var(--text-secondary)] mb-2">
          URL Pattern *
        </label>
        <input
          type="text"
          value={formData.platform_url_pattern}
          onChange={(e) => setFormData({ ...formData, platform_url_pattern: e.target.value })}
          className="input"
          placeholder="https://www.linkedin.com/jobs/*"
          required
        />
        <p className="text-xs text-[var(--text-muted)] mt-1">
          Use * as wildcard. e.g., https://*.linkedin.com/jobs/*
        </p>
      </div>

      <div>
        <label className="block text-sm text-[var(--text-secondary)] mb-2">
          Associated Profile
        </label>
        <select
          value={formData.profile_id}
          onChange={(e) => setFormData({ ...formData, profile_id: e.target.value })}
          className="input"
        >
          <option value="">Select a profile (optional)</option>
          {profiles?.map((profile) => (
            <option key={profile.id} value={profile.id}>
              {profile.name}
            </option>
          ))}
        </select>
      </div>

      <div className="flex gap-3 pt-4">
        <button
          type="submit"
          disabled={isSubmitting}
          className="btn btn-primary disabled:opacity-50"
        >
          {isSubmitting ? 'Creating...' : 'Create Blueprint'}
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
