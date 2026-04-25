'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/components/providers';
import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

function Sidebar() {
  const { user, logout } = useAuth();

  return (
    <aside className="w-64 bg-[var(--surface-elevated)] border-r border-[var(--border)] flex flex-col">
      <div className="p-6">
        <h1 className="text-xl font-bold text-white">AeroApply</h1>
      </div>

      <nav className="flex-1 px-4">
        <ul className="space-y-2">
          <li>
            <a href="/dashboard" className="block px-4 py-3 rounded-lg bg-[var(--surface-hover)] text-white">
              Dashboard
            </a>
          </li>
          <li>
            <a href="/dashboard/profiles" className="block px-4 py-3 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--surface-hover)] hover:text-white transition-colors">
              Profiles
            </a>
          </li>
          <li>
            <a href="/dashboard/blueprints" className="block px-4 py-3 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--surface-hover)] hover:text-white transition-colors">
              Blueprints
            </a>
          </li>
          <li>
            <a href="/dashboard/applications" className="block px-4 py-3 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--surface-hover)] hover:text-white transition-colors">
              Applications
            </a>
          </li>
          <li>
            <a href="/dashboard/linkedin" className="block px-4 py-3 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--surface-hover)] hover:text-white transition-colors">
              LinkedIn Apply
            </a>
          </li>
          <li>
            <a href="/dashboard/settings" className="block px-4 py-3 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--surface-hover)] hover:text-white transition-colors">
              Engine Settings
            </a>
          </li>
        </ul>
      </nav>

      <div className="p-4 border-t border-[var(--border)]">
        <div className="mb-4">
          <p className="text-sm text-white truncate">{user?.email}</p>
          <p className="text-xs text-[var(--text-muted)]">{user?.full_name}</p>
        </div>
        <button onClick={logout} className="btn btn-secondary w-full btn-sm">
          Sign out
        </button>
      </div>
    </aside>
  );
}

interface Application {
  id: string;
  status: string;
  job_id?: string;
  profile_id?: string;
  created_at: string;
}

function ApplicationFeed() {
  const { data: applications, isLoading } = useQuery<Application[]>({
    queryKey: ['applications'],
    queryFn: () => api.getApplications(),
  });

  return (
    <div className="flex-1 p-6 overflow-auto">
      <h2 className="text-lg font-semibold mb-4">Application Feed</h2>

      {isLoading ? (
        <div className="text-[var(--text-muted)]">Loading...</div>
      ) : applications && applications.length > 0 ? (
        <div className="space-y-4">
          {applications.map((app) => (
            <div key={app.id} className="card">
              <p className="text-white">Application {app.id.slice(0, 8)}...</p>
              <p className="text-[var(--text-muted)] text-sm">Status: {app.status}</p>
            </div>
          ))}
        </div>
      ) : (
        <div className="card text-center py-12">
          <p className="text-[var(--text-muted)] mb-4">No applications yet</p>
          <a href="/dashboard/linkedin" className="btn btn-primary btn-sm">Start Applying</a>
        </div>
      )}
    </div>
  );
}

function AnalyticsPanel() {
  const { data: profiles } = useQuery({
    queryKey: ['profiles'],
    queryFn: api.getProfiles,
  });

  return (
    <aside className="w-80 bg-[var(--surface-elevated)] border-l border-[var(--border)] p-6 overflow-auto">
      <h2 className="text-lg font-semibold mb-4">Analytics</h2>

      <div className="space-y-6">
        <div className="card">
          <p className="text-sm text-[var(--text-muted)]">Profiles</p>
          <p className="text-2xl font-bold">{profiles?.length || 0}</p>
        </div>

        <div className="card">
          <p className="text-sm text-[var(--text-muted)]">Applications</p>
          <p className="text-2xl font-bold">0</p>
        </div>

        <div className="card">
          <p className="text-sm text-[var(--text-muted)]">Success Rate</p>
          <p className="text-2xl font-bold">-</p>
        </div>
      </div>

      <div className="mt-6">
        <h3 className="text-sm font-medium mb-3">Quick Actions</h3>
        <div className="space-y-2">
          <a href="/dashboard/profiles" className="btn btn-primary w-full btn-sm">New Profile</a>
          <a href="/dashboard/blueprints" className="btn btn-secondary w-full btn-sm">Create Blueprint</a>
          <a href="/dashboard/linkedin" className="btn btn-secondary w-full btn-sm">LinkedIn Apply</a>
        </div>
      </div>
    </aside>
  );
}

export default function DashboardPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();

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
      <ApplicationFeed />
      <AnalyticsPanel />
    </div>
  );
}
