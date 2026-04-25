"use client";

import { useState } from "react";
import {
  Search,
  Filter,
  Clock,
  CheckCircle2,
  XCircle,
  AlertCircle,
  ExternalLink,
} from "lucide-react";
import { Button } from "./ui/button";
import { Input } from "./ui/input";
import { Badge } from "./ui/badge";
import { clsx } from "clsx";

type ApplicationStatus = "pending" | "in_progress" | "submitted" | "failed" | "skipped";

interface Application {
  id: string;
  title: string;
  company: string;
  status: ApplicationStatus;
  appliedAt: string;
  jobUrl: string;
  resumeUsed: string;
}

const mockApplications: Application[] = [
  {
    id: "1",
    title: "Senior Software Engineer",
    company: "TechCorp",
    status: "submitted",
    appliedAt: "2026-04-24T10:30:00Z",
    jobUrl: "https://linkedin.com/jobs/view/123",
    resumeUsed: "Software Engineering",
  },
  {
    id: "2",
    title: "Full Stack Developer",
    company: "StartupXYZ",
    status: "in_progress",
    appliedAt: "2026-04-24T09:15:00Z",
    jobUrl: "https://linkedin.com/jobs/view/124",
    resumeUsed: "Web Development",
  },
  {
    id: "3",
    title: "DevOps Engineer",
    company: "CloudScale",
    status: "failed",
    appliedAt: "2026-04-23T16:45:00Z",
    jobUrl: "https://linkedin.com/jobs/view/125",
    resumeUsed: "DevOps",
  },
  {
    id: "4",
    title: "Data Engineer",
    company: "DataDriven",
    status: "submitted",
    appliedAt: "2026-04-23T14:20:00Z",
    jobUrl: "https://linkedin.com/jobs/view/126",
    resumeUsed: "Data Engineering",
  },
];

const statusConfig: Record<ApplicationStatus, { icon: typeof CheckCircle2; color: string; label: string }> = {
  pending: { icon: Clock, color: "text-interactive-secondary", label: "Pending" },
  in_progress: { icon: AlertCircle, color: "text-accent-warning", label: "In Progress" },
  submitted: { icon: CheckCircle2, color: "text-accent-success", label: "Submitted" },
  failed: { icon: XCircle, color: "text-accent-error", label: "Failed" },
  skipped: { icon: AlertCircle, color: "text-interactive-secondary", label: "Skipped" },
};

export function ApplicationFeed() {
  const [filter, setFilter] = useState<ApplicationStatus | "all">("all");
  const [search, setSearch] = useState("");

  const filteredApps = mockApplications.filter((app) => {
    const matchesFilter = filter === "all" || app.status === filter;
    const matchesSearch =
      search === "" ||
      app.title.toLowerCase().includes(search.toLowerCase()) ||
      app.company.toLowerCase().includes(search.toLowerCase());
    return matchesFilter && matchesSearch;
  });

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="p-4 border-b border-surface-tertiary space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">Applications</h2>
          <Button>
            <Filter className="w-4 h-4 mr-2" />
            Filter
          </Button>
        </div>

        {/* Search */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-interactive-secondary" />
          <Input
            type="text"
            placeholder="Search applications..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-10"
          />
        </div>

        {/* Filter Tabs */}
        <div className="flex gap-2 overflow-x-auto pb-1">
          {(["all", "pending", "in_progress", "submitted", "failed"] as const).map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={clsx(
                "px-3 py-1.5 text-sm font-medium rounded-pill transition-colors whitespace-nowrap",
                filter === f
                  ? "bg-interactive-primary text-surface-primary"
                  : "text-interactive-secondary hover:text-interactive-primary hover:bg-surface-tertiary"
              )}
            >
              {f === "all" ? "All" : statusConfig[f].label}
            </button>
          ))}
        </div>
      </div>

      {/* Application List */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {filteredApps.map((app) => {
          const config = statusConfig[app.status];
          return (
            <div
              key={app.id}
              className="card-hover cursor-pointer"
            >
              <div className="flex items-start justify-between">
                <div className="flex-1 min-w-0">
                  <h3 className="font-medium truncate">{app.title}</h3>
                  <p className="text-sm text-interactive-secondary mt-0.5">
                    {app.company}
                  </p>
                </div>

                <config.icon className={clsx("w-5 h-5 flex-shrink-0", config.color)} />
              </div>

              <div className="flex items-center justify-between mt-3 pt-3 border-t border-surface-tertiary">
                <Badge variant={app.status === "submitted" ? "success" : app.status === "failed" ? "error" : "info"}>
                  {config.label}
                </Badge>

                <div className="flex items-center gap-2">
                  <span className="text-xs text-interactive-secondary">
                    {new Date(app.appliedAt).toLocaleDateString()}
                  </span>
                  <Button variant="ghost" size="icon" className="w-6 h-6">
                    <ExternalLink className="w-3 h-3" />
                  </Button>
                </div>
              </div>

              <div className="mt-2 text-xs text-interactive-secondary">
                Resume: {app.resumeUsed}
              </div>
            </div>
          );
        })}

        {filteredApps.length === 0 && (
          <div className="flex flex-col items-center justify-center h-64 text-interactive-secondary">
            <Briefcase className="w-12 h-12 mb-4 opacity-50" />
            <p>No applications found</p>
          </div>
        )}
      </div>
    </div>
  );
}

function Briefcase({ className }: { className?: string }) {
  return (
    <svg
      className={className}
      fill="none"
      stroke="currentColor"
      viewBox="0 0 24 24"
      xmlns="http://www.w3.org/2000/svg"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeWidth={1.5}
        d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
      />
    </svg>
  );
}
