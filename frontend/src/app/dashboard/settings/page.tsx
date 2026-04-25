'use client';

import { useState } from 'react';
import { useAuth } from '@/components/providers';
import { api } from '@/lib/api';

export default function BotSettingsPage() {
  const { user } = useAuth();
  const [isSaving, setIsSaving] = useState(false);
  const [saveStatus, setSaveStatus] = useState<string | null>(null);

  const [config, setConfig] = useState({
    ai_provider: 'openai',
    llm_api_url: 'https://api.minimax.chat/v1/',
    llm_api_key: 'sk-cp-AmREhddmO_gVFGbnJqolyn1_OYPV3a9kl0a-K8Rj3k_qSmtdZWgE-4mKVU8bGkptmUiKTNJJ7nGG8Z1ip_kCUL3KeVRxAwAnoCJgE0Bjy4qiHKQiLP1h4rk',
    llm_model: 'minimax-m2.7',
    username: '',
    password: ''
  });

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSaving(true);
    setSaveStatus(null);
    try {
      // Direct fetch call since we might not have updated lib/api yet
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/api/bot-config/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
      });
      if (response.ok) {
        setSaveStatus('success');
      } else {
        setSaveStatus('error');
      }
    } catch (err) {
      setSaveStatus('error');
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="min-h-screen bg-black text-white p-8">
      <div className="max-w-2xl mx-auto">
        <header className="mb-8">
          <h1 className="text-3xl font-bold mb-2">Engine Configuration</h1>
          <p className="text-gray-400">Simplified UI for your AI Auto-Apply Bot</p>
        </header>

        <form onSubmit={handleSave} className="space-y-6">
          <section className="bg-[#0a0a0a] border border-[#2a2a2a] rounded-xl p-6">
            <h2 className="text-lg font-semibold mb-4 border-b border-[#2a2a2a] pb-2 text-gray-200">AI Model Settings (Minimax)</h2>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-1 text-gray-400">API Provider</label>
                <input 
                  type="text" 
                  className="input w-full"
                  value={config.ai_provider}
                  onChange={(e) => setConfig({...config, ai_provider: e.target.value})}
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 text-gray-400">LLM API URL</label>
                <input 
                  type="text" 
                  className="input w-full"
                  value={config.llm_api_url}
                  onChange={(e) => setConfig({...config, llm_api_url: e.target.value})}
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 text-gray-400">LLM Model</label>
                <input 
                  type="text" 
                  className="input w-full"
                  value={config.llm_model}
                  onChange={(e) => setConfig({...config, llm_model: e.target.value})}
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 text-gray-400">LLM API Key</label>
                <input 
                  type="password" 
                  className="input w-full"
                  value={config.llm_api_key}
                  onChange={(e) => setConfig({...config, llm_api_key: e.target.value})}
                />
              </div>
            </div>
          </section>

          <section className="bg-[#0a0a0a] border border-[#2a2a2a] rounded-xl p-6">
            <h2 className="text-lg font-semibold mb-4 border-b border-[#2a2a2a] pb-2 text-gray-200">LinkedIn Credentials</h2>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1 text-gray-400">Email/Username</label>
                <input 
                  type="text" 
                  className="input w-full"
                  placeholder="name@example.com"
                  value={config.username}
                  onChange={(e) => setConfig({...config, username: e.target.value})}
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 text-gray-400">Password</label>
                <input 
                  type="password" 
                  className="input w-full"
                  placeholder="••••••••"
                  value={config.password}
                  onChange={(e) => setConfig({...config, password: e.target.value})}
                />
              </div>
            </div>
          </section>

          <div className="flex items-center gap-4">
            <button 
              type="submit" 
              disabled={isSaving}
              className="btn btn-primary min-w-[120px]"
            >
              {isSaving ? 'Saving...' : 'Update Bot Config'}
            </button>
            {saveStatus === 'success' && <span className="text-green-500 text-sm">✓ Config Updated Successfully</span>}
            {saveStatus === 'error' && <span className="text-red-500 text-sm">✗ Failed to update config</span>}
          </div>
        </form>
      </div>
    </div>
  );
}
