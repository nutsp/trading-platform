import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Trading Research Dashboard",
  description: "Read-only experiment inspection dashboard",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <div className="min-h-screen">
          <header className="border-b border-surface-border bg-surface-raised/80 backdrop-blur sticky top-0 z-50">
            <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
              <Link href="/" className="text-lg font-bold text-white no-underline hover:text-white">
                Trading Research
              </Link>
              <nav className="flex gap-6 text-sm">
                <Link href="/">Home</Link>
                <Link href="/experiments">Experiments</Link>
                <Link href="/compare">Compare</Link>
                <a
                  href="http://127.0.0.1:8000/docs"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  API Docs
                </a>
              </nav>
            </div>
          </header>
          <main className="mx-auto max-w-7xl px-6 py-8">{children}</main>
        </div>
      </body>
    </html>
  );
}
