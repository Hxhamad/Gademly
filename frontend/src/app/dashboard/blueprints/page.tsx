'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/components/providers';
import { useQuery } from '@tanstack/react-query';
import { api, BlueprintResponse } from '@/lib/api';
import { BlueprintForm } from '@/components/BlueprintForm';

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
            <a href="/dashboard/blueprints" className="block px-4 py-3 rounded-lg bg-[var(--surface-hover)] text-white">
              Blueprints
            </a>
          </li>
          <li>
            <a href="/dashboard/applications" className="block px-4 py-3 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--surface-hover)] hover:text-white transition-colors">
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
    case 'active':
      return 'bg-green-900/30 text-green-400';
    case 'validating':
      return 'bg-yellow-900/30 text-yellow-400';
    case 'draft':
      return 'bg-[var(--surface-hover)] text-[var(--text-muted)]';
    case 'deprecated':
      return 'bg-red-900/30 text-red-400';
    default:
      return 'bg-[var(--surface-hover)] text-[var(--text-muted)]';
  }
}

export default function BlueprintsPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();
  const [showCreateForm, setShowCreateForm] = useState(false);

  const { data: blueprints, isLoading: blueprintsLoading } = useQuery<BlueprintResponse[]>({
    queryKey: ['blueprints'],
    queryFn: () => api.getBlueprints(),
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
            <h1 className="text-2xl font-bold text-white">Execution Blueprints</h1>
            <p className="text-[var(--text-muted)]">Compiled AI execution plans</p>
          </div>
          <button
            onClick={() => setShowCreateForm(true)}
            className="btn btn-primary"
          >
            + New Blueprint
          </button>
        </div>

        {showCreateForm && (
          <div className="card mb-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold">Create New Blueprint</h2>
              <button
                onClick={() => setShowCreateForm(false)}
                className="text-[var(--text-muted)] hover:text-white"
              >
                Close
              </button>
            </div>
            <BlueprintForm
              onSuccess={() => setShowCreateForm(false)}
              onCancel={() => setShowCreateForm(false)}
            />
          </div>
        )}

        {blueprintsLoading ? (
          <div className="text-[var(--text-muted)]">Loading blueprints...</div>
        ) : blueprints && blueprints.length > 0 ? (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {blueprints.map((bp) => (
              <div key={bp.id} className="card">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <h3 className="text-lg font-semibold text-white">{bp.name}</h3>
                    <p className="text-sm text-[var(--text-muted)] capitalize">{bp.platform}</p>
                  </div>
                  <span className={`text-xs px-2 py-1 rounded-full ${getStatusColor(bp.status)}`}>
                    {bp.status}
                  </span>
                </div>
                <div className="space-y-2 text-sm">
                  <p className="text-[var(--text-secondary)] truncate" title={bp.platform_url_pattern}>
                    {bp.platform_url_pattern}
                  </p>
                  <div className="flex justify-between text-[var(--text-muted)]">
                    <span>Executions: {bp.execution_count}</span>
                    <span>Success: {bp.success_count}</span>
                  </div>
                  <div className="flex gap-2 pt-2">
                    {bp.is_validated ? (
                      <span className="text-xs text-green-400">Validated</span>
                    ) : (
                      <span className="text-xs text-yellow-400">Not Validated</span>
                    )}
                    <span className="text-xs text-[var(--text-muted)]">v{bp.version}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="card text-center py-12">
            <p className="text-[var(--text-muted)] mb-4">No blueprints yet</p>
            <button
              onClick={() => setShowCreateForm(true)}
              className="btn btn-primary"
            >
              Create Your First Blueprint
            </button>
          </div>
        )}
      </main>
    </div>
  );
}
