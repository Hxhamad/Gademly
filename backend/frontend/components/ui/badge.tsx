import { clsx } from "clsx";

interface BadgeProps {
  variant?: "success" | "error" | "warning" | "info";
  children: React.ReactNode;
  className?: string;
}

export function Badge({ variant = "info", children, className }: BadgeProps) {
  const variants = {
    success: "badge-success",
    error: "badge-error",
    warning: "badge-warning",
    info: "badge-info",
  };

  return (
    <span className={clsx(variants[variant], className)}>
      {children}
    </span>
  );
}
