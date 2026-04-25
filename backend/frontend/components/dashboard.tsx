"use client";

import { useState } from "react";
import { Sidebar } from "./sidebar";
import { ApplicationFeed } from "./application-feed";
import { AnalyticsPanel } from "./analytics-panel";
import { Header } from "./header";

export function Dashboard() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  return (
    <div className="min-h-screen bg-surface-primary">
      {/* Header */}
      <Header />

      <div className="flex h-[calc(100vh-64px)]">
        {/* Sidebar - Left Column */}
        <Sidebar
          collapsed={sidebarCollapsed}
          onToggle={() => setSidebarCollapsed(!sidebarCollapsed)}
        />

        {/* Main Content - Center Column */}
        <main className="flex-1 overflow-hidden border-x border-surface-tertiary">
          <ApplicationFeed />
        </main>

        {/* Analytics - Right Column */}
        <aside className="w-80 xl:w-96 overflow-y-auto bg-surface-secondary">
          <AnalyticsPanel />
        </aside>
      </div>
    </div>
  );
}
