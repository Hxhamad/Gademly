"use client";

import {
  TrendingUp,
  TrendingDown,
  Clock,
  Target,
  Zap,
  Activity,
} from "lucide-react";
import { clsx } from "clsx";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Bar,
} from "recharts";

const weeklyData = [
  { day: "Mon", applications: 12, success: 10 },
  { day: "Tue", applications: 19, success: 17 },
  { day: "Wed", applications: 8, success: 7 },
  { day: "Thu", applications: 24, success: 22 },
  { day: "Fri", applications: 16, success: 15 },
  { day: "Sat", applications: 5, success: 4 },
  { day: "Sun", applications: 2, success: 2 },
];

const platformData = [
  { name: "LinkedIn", count: 156, color: "#0A66C2" },
  { name: "Indeed", count: 42, color: "#2557A7" },
  { name: "Glassdoor", count: 28, color: "#0CAA41" },
  { name: "Other", count: 34, color: "#888888" },
];

interface StatCardProps {
  label: string;
  value: string | number;
  change?: number;
  icon: React.ReactNode;
}

function StatCard({ label, value, change, icon }: StatCardProps) {
  const isPositive = change && change > 0;

  return (
    <div className="card">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-interactive-secondary">{label}</p>
          <p className="text-2xl font-bold mt-1">{value}</p>
          {change !== undefined && (
            <div
              className={clsx(
                "flex items-center gap-1 text-xs mt-1",
                isPositive ? "text-accent-success" : "text-accent-error"
              )}
            >
              {isPositive ? (
                <TrendingUp className="w-3 h-3" />
              ) : (
                <TrendingDown className="w-3 h-3" />
              )}
              <span>{Math.abs(change)}%</span>
            </div>
          )}
        </div>
        <div className="p-2 rounded-pill bg-surface-tertiary">{icon}</div>
      </div>
    </div>
  );
}

export function AnalyticsPanel() {
  return (
    <div className="p-4 space-y-6">
      {/* Stats Grid */}
      <div className="grid grid-cols-2 gap-3">
        <StatCard
          label="Total Applied"
          value={230}
          change={12}
          icon={<Target className="w-4 h-4" />}
        />
        <StatCard
          label="Success Rate"
          value="94%"
          change={2}
          icon={<Activity className="w-4 h-4" />}
        />
        <StatCard
          label="Avg. Time"
          value="2.3 min"
          icon={<Clock className="w-4 h-4" />}
        />
        <StatCard
          label="Captchas Solved"
          value={18}
          icon={<Zap className="w-4 h-4" />}
        />
      </div>

      {/* Weekly Chart */}
      <div className="card">
        <h3 className="text-sm font-medium mb-4">Weekly Applications</h3>
        <div className="h-40">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={weeklyData}>
              <defs>
                <linearGradient id="colorApps" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#ffffff" stopOpacity={0.3} />
                  <stop offset="95%" stopColor="#ffffff" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1a1a1a" />
              <XAxis
                dataKey="day"
                stroke="#888888"
                fontSize={10}
                tickLine={false}
              />
              <YAxis stroke="#888888" fontSize={10} tickLine={false} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#111111",
                  border: "1px solid #1a1a1a",
                  borderRadius: "8px",
                }}
                labelStyle={{ color: "#ffffff" }}
              />
              <Area
                type="monotone"
                dataKey="applications"
                stroke="#ffffff"
                fillOpacity={1}
                fill="url(#colorApps)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Platform Distribution */}
      <div className="card">
        <h3 className="text-sm font-medium mb-4">Platform Distribution</h3>
        <div className="space-y-3">
          {platformData.map((platform) => (
            <div key={platform.name} className="flex items-center gap-3">
              <div
                className="w-3 h-3 rounded-full"
                style={{ backgroundColor: platform.color }}
              />
              <span className="flex-1 text-sm">{platform.name}</span>
              <span className="text-sm text-interactive-secondary">
                {platform.count}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Active Blueprints */}
      <div className="card">
        <h3 className="text-sm font-medium mb-4">Active Blueprints</h3>
        <div className="space-y-3">
          {[
            { name: "LinkedIn Easy Apply", executions: 156, success: 98 },
            { name: "Indeed Quick Apply", executions: 42, success: 95 },
            { name: "Glassdoor Profile", executions: 28, success: 92 },
          ].map((bp) => (
            <div
              key={bp.name}
              className="flex items-center justify-between py-2 border-b border-surface-tertiary last:border-0"
            >
              <span className="text-sm">{bp.name}</span>
              <div className="flex items-center gap-3 text-xs text-interactive-secondary">
                <span>{bp.executions} runs</span>
                <span className="text-accent-success">{bp.success}%</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
