import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "./providers";

export const metadata: Metadata = {
  title: "AeroApply | Professional Career Orchestration",
  description:
    "High-performance, multi-tenant job application platform with Compiled AI technology.",
  icons: {
    icon: "/favicon.ico",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-surface-primary">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
