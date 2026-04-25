'use client';

import { useState, useEffect, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/components/providers';
import { api } from '@/lib/api';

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
            <Link href="/dashboard/profiles" className="block px-4 py-3 rounded-lg text-[var(--text-secondary)] hover:bg-[var(--surface-hover)] hover:text-white transition-colors">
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
          <li>
            <Link href="/dashboard/linkedin" className="block px-4 py-3 rounded-lg bg-[var(--surface-hover)] text-white">
              LinkedIn Apply
            </Link>
          </li>
        </ul>
      </nav>
    </aside>
  );
}

interface SearchConfig {
  keywords: string;
  location: string;
}

interface ApplyStatus {
  session_id: string;
  status: string;
  message: string;
  applied_count: number;
  current_search?: string;
  error?: string;
  needs_verification: boolean;
}

export default function LinkedInApplyPage() {
  const { user, isLoading: authLoading } = useAuth();
  const router = useRouter();

  const [isRunning, setIsRunning] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [status, setStatus] = useState<ApplyStatus | null>(null);
  const [verificationCode, setVerificationCode] = useState('');
  const [profiles, setProfiles] = useState<any[]>([]);
  const [selectedProfileId, setSelectedProfileId] = useState<string>('');
  const [searches, setSearches] = useState<SearchConfig[]>([
    { keywords: '', location: '' },
  ]);
  const [logs, setLogs] = useState<string[]>([]);

  useEffect(() => {
    if (!authLoading && !user) {
      router.push('/login');
    }
  }, [user, authLoading, router]);

  useEffect(() => {
    // Load profiles
    api.getProfiles().then(setProfiles).catch(console.error);
  }, []);

  // Poll for status updates
  useEffect(() => {
    if (!sessionId || !isRunning) return;

    const interval = setInterval(async () => {
      try {
        const s = await api.getLinkedInStatus(sessionId);
        setStatus(s);

        // Add to logs
        if (s.message) {
          setLogs(prev => [...prev.slice(-50), `[${new Date().toLocaleTimeString()}] ${s.message}`]);
        }

        // Check if done
        if (s.status === 'completed' || s.status === 'error' || s.status === 'stopped') {
          setIsRunning(false);
        }
      } catch (e) {
        console.error('Failed to get status:', e);
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [sessionId, isRunning]);

  const addSearch = () => {
    setSearches([...searches, { keywords: '', location: '' }]);
  };

  const removeSearch = (index: number) => {
    if (searches.length > 1) {
      setSearches(searches.filter((_, i) => i !== index));
    }
  };

  const updateSearch = (index: number, field: 'keywords' | 'location', value: string) => {
    const updated = [...searches];
    updated[index][field] = value;
    setSearches(updated);
  };

  const startApply = async () => {
    try {
      const validSearches = searches.filter(s => s.keywords.trim());
      if (!selectedProfileId) {
        alert('Please select a profile');
        return;
      }
      if (validSearches.length === 0) {
        alert('Please add at least one search keyword');
        return;
      }

      setLogs(['Starting LinkedIn auto-apply...']);
      const result = await api.startLinkedInApply(validSearches, selectedProfileId);
      setSessionId(result.session_id);
      setIsRunning(true);
      setLogs(prev => [...prev, `Session started: ${result.session_id}`]);
    } catch (e: any) {
      alert('Failed to start: ' + e.message);
    }
  };

  const stopApply = async () => {
    if (!sessionId) return;
    try {
      await api.stopLinkedInApply(sessionId);
      setIsRunning(false);
      setLogs(prev => [...prev, 'Stopped by user']);
    } catch (e: any) {
      alert('Failed to stop: ' + e.message);
    }
  };

  const submitVerification = async () => {
    if (!sessionId || !verificationCode.trim()) return;
    try {
      await api.submitLinkedInVerification(sessionId, verificationCode.trim());
      setVerificationCode('');
      setLogs(prev => [...prev, `Verification code submitted: ${verificationCode.slice(0, 2)}***`]);
    } catch (e: any) {
      alert('Failed to submit: ' + e.message);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'running': return 'text-blue-400';
      case 'waiting_verification': return 'text-yellow-400';
      case 'completed': return 'text-green-400';
      case 'error': return 'text-red-400';
      default: return 'text-gray-400';
    }
  };

  if (authLoading || !user) {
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
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-white">LinkedIn Auto-Apply</h1>
          <p className="text-[var(--text-muted)]">Automatically apply to jobs on LinkedIn</p>
        </div>

        {/* Verification Code Input - Show when needed */}
        {status?.needs_verification && (
          <div className="card mb-6 border-yellow-500/50">
            <div className="flex items-center gap-4">
              <div className="flex-1">
                <h3 className="text-yellow-400 font-semibold mb-1">Verification Required!</h3>
                <p className="text-sm text-[var(--text-muted)]">
                  LinkedIn sent a code to your email or phone. Enter it below:
                </p>
              </div>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={verificationCode}
                  onChange={(e) => setVerificationCode(e.target.value)}
                  placeholder="123456"
                  className="input w-32"
                  maxLength={10}
                />
                <button onClick={submitVerification} className="btn btn-primary">
                  Submit
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Status Card */}
        {isRunning && status && (
          <div className="card mb-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-white font-semibold">Status</h3>
                <p className={`text-lg ${getStatusColor(status.status)}`}>{status.status}</p>
              </div>
              <div className="text-right">
                <p className="text-sm text-[var(--text-muted)]">Applications</p>
                <p className="text-3xl font-bold text-green-400">{status.applied_count}</p>
              </div>
            </div>

            {status.current_search && (
              <p className="text-sm text-[var(--text-secondary)] mb-2">
                Current: <span className="text-white">{status.current_search}</span>
              </p>
            )}

            {status.error && (
              <p className="text-sm text-red-400">Error: {status.error}</p>
            )}
          </div>
        )}

        {/* Search Configuration */}
        <div className="card mb-6">
          <h3 className="text-white font-semibold mb-4">Search Configuration</h3>

          {/* Profile Selection */}
          <div className="mb-4">
            <label className="block text-sm text-[var(--text-muted)] mb-2">Profile to Use</label>
            <select
              value={selectedProfileId}
              onChange={(e) => setSelectedProfileId(e.target.value)}
              className="input w-full max-w-xs"
              disabled={isRunning}
            >
              <option value="">Select a profile...</option>
              {profiles.map(p => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          </div>

          {/* Search Keywords */}
          <div className="space-y-3 mb-4">
            {searches.map((search, index) => (
              <div key={index} className="flex gap-3 flex-wrap xl:flex-nowrap items-center">
                <div className="flex-1 min-w-[200px]">
                  <label className="block text-xs text-[var(--text-muted)] mb-1">Job Role / Keywords *</label>
                  <input
                    type="text"
                    value={search.keywords}
                    onChange={(e) => updateSearch(index, 'keywords', e.target.value)}
                    placeholder="e.g. developer, teacher"
                    className="input"
                    disabled={isRunning}
                  />
                </div>
                <div className="flex-1 xl:flex-none xl:w-56 min-w-[150px]">
                  <label className="block text-xs text-[var(--text-muted)] mb-1">Location (Optional)</label>
                  <input
                    type="text"
                    value={search.location}
                    onChange={(e) => updateSearch(index, 'location', e.target.value)}
                    placeholder="e.g. Jeddah"
                    className="input"
                    disabled={isRunning}
                  />
                </div>
                {searches.length > 1 && !isRunning && (
                  <div className="flex-none self-end pb-[2px]">
                    <button
                      onClick={() => removeSearch(index)}
                      className="btn btn-secondary btn-sm h-[42px]"
                    >
                      Remove
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>

          {!isRunning && (
            <button onClick={addSearch} className="btn btn-secondary btn-sm mb-4">
              + Add Search
            </button>
          )}

          {/* Action Buttons */}
          <div className="flex gap-3">
            {!isRunning ? (
              <button onClick={startApply} className="btn btn-primary">
                Start Applying
              </button>
            ) : (
              <button onClick={stopApply} className="btn btn-danger">
                Stop
              </button>
            )}
          </div>
        </div>

        {/* Logs */}
        <div className="card">
          <h3 className="text-white font-semibold mb-4">Live Logs</h3>
          <div className="bg-black/30 rounded-lg p-4 h-64 overflow-auto font-mono text-sm">
            {logs.length === 0 ? (
              <p className="text-[var(--text-muted)]">No logs yet. Start the auto-apply to see progress.</p>
            ) : (
              logs.map((log, i) => (
                <p key={i} className="text-green-400 mb-1">{log}</p>
              ))
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
