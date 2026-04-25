'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/components/providers';
import { useQuery } from '@tanstack/react-query';
import { api, ApplicationResponse } from '@/lib/api';

function Sidebar() {
  return (
    <aside className="w-64 bg-[var(--surface-elevated)] border-r border-[var(--border)] flex flex-col">
      <div className="p-6">
        <h1 className="text-xl font-bold text-white">AeroApply</h1>
      </div>

      <nav className="flex-1 px-4">
        <ul className="space-y-2">
          <li>
            <a href="/dashboard" className="block px-4 py-3 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--surface-hover)] hover:text-white transition-colors">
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
            <a href="/dashboard/applications" className="block px-4 py-3 rounded-lg bg-[var(--surface-hover)] text-white">
              Applications
            </a>
          </li>
        </ul>
      </nav>
    </aside>
  );
}

function getStatusColor(status: string): string {
  switch (status) {
    case 'submitted':
      return 'bg-green-900/30 text-green-400';
    case 'in_progress':
      return 'bg-blue-900/30 text-blue-400';
    case 'pending':
      return 'bg-yellow-900/30 text-yellow-400';
    case 'failed':
      return 'bg-red-900/30 text-red-400';
    case 'skipped':
      return 'bg-[var(--surface-hover)] text-[var(--text-muted)]';
    default:
      return 'bg-[var(--surface-hover)] text-[var(--text-muted)]';
  }
}

export default function ApplicationsPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();

  const { data: applications, isLoading: appsLoading } = useQuery<ApplicationResponse[]>({
    queryKey: ['applications'],
    queryFn: () => api.getApplications(),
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

  const stats = {
    total: applications?.length || 0,
    submitted: applications?.filter(a => a.status === 'submitted').length || 0,
    inProgress: applications?.filter(a => a.status === 'in_progress').length || 0,
    failed: applications?.filter(a => a.status === 'failed').length || 0,
  };

  return (
    <div className="min-h-screen flex">
      <Sidebar />

      <main className="flex-1 p-6 overflow-auto">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-white">Applications</h1>
          <p className="text-[var(--text-muted)]">Track your job applications</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-4 gap-4 mb-6">
          <div className="card">
            <p className="text-sm text-[var(--text-muted)]">Total</p>
            <p className="text-2xl font-bold">{stats.total}</p>
          </div>
          <div className="card">
            <p className="text-sm text-[var(--text-muted)]">Submitted</p>
            <p className="text-2xl font-bold text-green-400">{stats.submitted}</p>
          </div>
          <div className="card">
            <p className="text-sm text-[var(--text-muted)]">In Progress</p>
            <p className="text-2xl font-bold text-blue-400">{stats.inProgress}</p>
          </div>
          <div className="card">
            <p className="text-sm text-[var(--text-muted)]">Failed</p>
            <p className="text-2xl font-bold text-red-400">{stats.failed}</p>
          </div>
        </div>

        {appsLoading ? (
          <div className="text-[var(--text-muted)]">Loading applications...</div>
        ) : applications && applications.length > 0 ? (
          <div className="space-y-4">
            {applications.map((app) => (
              <div key={app.id} className="card">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="flex items-center gap-3 mb-2">
                      <h3 className="text-lg font-semibold text-white">
                        Application {app.id.slice(0, 8)}...
                      </h3>
                      <span className={`text-xs px-2 py-1 rounded-full ${getStatusColor(app.status)}`}>
                        {app.status}
                      </span>
                    </div>
                    <p className="text-sm text-[var(--text-muted)]">
                      Profile: {app.profile_id?.slice(0, 8)}... | Blueprint: {app.blueprint_id?.slice(0, 8)}...
                    </p>
                    {app.application_url && (
                      <p className="text-sm text-[var(--text-secondary)] truncate max-w-md" title={app.application_url}>
                        URL: {app.application_url}
                      </p>
                    )}
                    {app.error_message && (
                      <p className="text-sm text-red-400 mt-2">Error: {app.error_message}</p>
                    )}
                  </div>
                  <div className="text-right text-sm text-[var(--text-muted)]">
                    <p>{app.created_at ? new Date(app.created_at).toLocaleDateString() : '-'}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="card text-center py-12">
            <p className="text-[var(--text-muted)] mb-4">No applications yet</p>
            <a href="/dashboard/blueprints" className="btn btn-primary">
              Go to Blueprints
            </a>
          </div>
        )}
      </main>
    </div>
  );
}
