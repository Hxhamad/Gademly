"use client";

import {
  LayoutDashboard,
  Briefcase,
  Users,
  FileText,
  Play,
  ChevronLeft,
  ChevronRight,
  Zap,
} from "lucide-react";
import { clsx } from "clsx";
import { Button } from "./ui/button";

interface SidebarProps {
  collapsed: boolean;
  onToggle: () => void;
}

const navItems = [
  { icon: LayoutDashboard, label: "Dashboard", href: "/" },
  { icon: Briefcase, label: "Jobs", href: "/jobs" },
  { icon: Users, label: "Profiles", href: "/profiles" },
  { icon: FileText, label: "Blueprints", href: "/blueprints" },
];

const actionItems = [
  { icon: Play, label: "Start Bot", href: "/start", primary: true },
];

export function Sidebar({ collapsed, onToggle }: SidebarProps) {
  return (
    <aside
      className={clsx(
        "h-full bg-surface-secondary border-r border-surface-tertiary transition-all duration-300 flex flex-col",
        collapsed ? "w-16" : "w-64"
      )}
    >
      {/* Navigation */}
      <nav className="flex-1 p-3 space-y-1">
        {navItems.map((item) => (
          <a
            key={item.href}
            href={item.href}
            className={clsx(
              "flex items-center gap-3 px-3 py-2.5 rounded-pill transition-colors",
              "text-interactive-secondary hover:text-interactive-primary hover:bg-surface-tertiary",
              "group"
            )}
          >
            <item.icon className="w-5 h-5 flex-shrink-0" />
            {!collapsed && (
              <span className="text-sm font-medium">{item.label}</span>
            )}
          </a>
        ))}
      </nav>

      {/* Divider */}
      <div className="mx-3 h-px bg-surface-tertiary" />

      {/* Actions */}
      <div className="p-3 space-y-2">
        {actionItems.map((item) => (
          <a
            key={item.href}
            href={item.href}
            className={clsx(
              "flex items-center gap-3 px-3 py-2.5 rounded-pill transition-colors",
              item.primary
                ? "bg-interactive-primary text-surface-primary hover:bg-interactive-hover"
                : "text-interactive-secondary hover:text-interactive-primary hover:bg-surface-tertiary"
            )}
          >
            <item.icon className="w-5 h-5 flex-shrink-0" />
            {!collapsed && (
              <span className="text-sm font-medium">{item.label}</span>
            )}
          </a>
        ))}
      </div>

      {/* Collapsible Toggle */}
      <div className="p-3 border-t border-surface-tertiary">
        <Button
          variant="ghost"
          size="sm"
          onClick={onToggle}
          className="w-full justify-center"
        >
          {collapsed ? (
            <ChevronRight className="w-4 h-4" />
          ) : (
            <>
              <ChevronLeft className="w-4 h-4" />
              <span className="ml-2">Collapse</span>
            </>
          )}
        </Button>
      </div>

      {/* Status */}
      {!collapsed && (
        <div className="p-4 border-t border-surface-tertiary">
          <div className="flex items-center gap-2 text-xs text-interactive-secondary">
            <Zap className="w-3 h-3 text-accent-success" />
            <span>Worker Active</span>
          </div>
        </div>
      )}
    </aside>
  );
}
