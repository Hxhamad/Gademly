"use client";

import { Bell, User, Settings } from "lucide-react";
import { Button } from "./ui/button";

export function Header() {
  return (
    <header className="h-16 border-b border-surface-tertiary bg-surface-primary px-6 flex items-center justify-between">
      {/* Logo */}
      <div className="flex items-center gap-3">
        <div className="w-8 h-8 rounded-full bg-gradient-to-br from-interactive-primary to-interactive-secondary flex items-center justify-center">
          <span className="text-surface-primary font-bold text-sm">A</span>
        </div>
        <span className="text-lg font-semibold tracking-tight">AeroApply</span>
      </div>

      {/* Actions */}
      <div className="flex items-center gap-2">
        <Button variant="ghost" size="icon">
          <Bell className="w-5 h-5" />
        </Button>
        <Button variant="ghost" size="icon">
          <Settings className="w-5 h-5" />
        </Button>
        <div className="w-8 h-8 rounded-full bg-surface-tertiary flex items-center justify-center">
          <User className="w-4 h-4" />
        </div>
      </div>
    </header>
  );
}
