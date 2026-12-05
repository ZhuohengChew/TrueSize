import type { Metadata, Viewport } from "next";
import { Plus_Jakarta_Sans } from "next/font/google";
import { Suspense } from "react";
import Header from "@/components/Header";
import TabBar from "@/components/TabBar";
import "./globals.css";

const jakarta = Plus_Jakarta_Sans({ subsets: ["latin"], variable: "--font-jakarta", display: "swap" });

export const metadata: Metadata = {
  title: "TrueSize",
  description: "See products in your room at real size before you buy.",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#ffffff" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${jakarta.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col">
        <Suspense fallback={<div className="h-[69px] border-b border-line bg-surface" />}><Header /></Suspense>
        <main className="flex-1">{children}</main>
        <Suspense fallback={null}><TabBar /></Suspense>
      </body>
    </html>
  );
}
