'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/components/providers';
import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { ProfileForm } from '@/components/ProfileForm';

import Link from 'next/link';

function Sidebar() {
  return (
    <aside className="w-64 bg-[var(--surface-elevated)] border-r border-[var(--border)] flex flex-col">
      <div className="p-6">
        <h1 className="text-xl font-bold text-white">AeroApply</h1>
      </div>

      <nav className="flex-1 px-4">
        <ul className="space-y-2">
          <li>
            <Link href="/dashboard" className="block px-4 py-3 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--surface-hover)] hover:text-white transition-colors">
              Dashboard
            </Link>
          </li>
          <li>
            <Link href="/dashboard/profiles" className="block px-4 py-3 rounded-lg bg-[var(--surface-hover)] text-white">
              Profiles
            </Link>
          </li>
          <li>
            <Link href="/dashboard/blueprints" className="block px-4 py-3 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--surface-hover)] hover:text-white transition-colors">
              Blueprints
            </Link>
          </li>
          <li>
            <Link href="/dashboard/applications" className="block px-4 py-3 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--surface-hover)] hover:text-white transition-colors">
              Applications
            </Link>
          </li>
        </ul>
      </nav>
    </aside>
  );
}

export default function ProfilesPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();
  const [showCreateForm, setShowCreateForm] = useState(false);

  const { data: profiles, isLoading: profilesLoading } = useQuery({
    queryKey: ['profiles'],
    queryFn: api.getProfiles,
  });

  useEffect(() => {
    if (!isLoading && !user) {
      router.push('/login');
    }
  }, [user, isLoading, router]);

  if (isLoading || !user) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-[var(--text-muted)]">Loading...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex">
      <Sidebar />

      <main className="flex-1 p-6 overflow-auto">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-white">Professional Profiles</h1>
            <p className="text-[var(--text-muted)]">Manage your career profiles</p>
          </div>
          <button
            onClick={() => setShowCreateForm(true)}
            className="btn btn-primary"
          >
            + New Profile
          </button>
        </div>

        {showCreateForm && (
          <div className="card mb-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold">Create New Profile</h2>
              <button
                onClick={() => setShowCreateForm(false)}
                className="text-[var(--text-muted)] hover:text-white"
              >
                Close
              </button>
            </div>
            <ProfileForm
              onSuccess={() => setShowCreateForm(false)}
              onCancel={() => setShowCreateForm(false)}
            />
          </div>
        )}

        {profilesLoading ? (
          <div className="text-[var(--text-muted)]">Loading profiles...</div>
        ) : profiles && profiles.length > 0 ? (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {profiles.map((profile) => (
              <div key={profile.id} className="card">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h3 className="text-lg font-semibold text-white">{profile.name}</h3>
                    {profile.is_default && (
                      <span className="text-xs bg-[var(--surface-hover)] text-[var(--text-muted)] px-2 py-1 rounded-full">
                        Default
                      </span>
                    )}
                  </div>
                </div>
                <div className="space-y-2 text-sm">
                  <p className="text-[var(--text-secondary)]">
                    {profile.personal_info?.first_name} {profile.personal_info?.last_name}
                  </p>
                  <p className="text-[var(--text-muted)]">
                    {profile.personal_info?.email}
                  </p>
                  <div className="flex flex-wrap gap-1 pt-2">
                    {profile.skills?.slice(0, 4).map((skill, i) => (
                      <span
                        key={i}
                        className="text-xs bg-[var(--surface)] text-[var(--text-secondary)] px-2 py-1 rounded"
                      >
                        {skill}
                      </span>
                    ))}
                    {profile.skills && profile.skills.length > 4 && (
                      <span className="text-xs text-[var(--text-muted)]">
                        +{profile.skills.length - 4} more
                      </span>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="card text-center py-12">
            <p className="text-[var(--text-muted)] mb-4">No profiles yet</p>
            <button
              onClick={() => setShowCreateForm(true)}
              className="btn btn-primary"
            >
              Create Your First Profile
            </button>
          </div>
        )}
      </main>
    </div>
  );
}
