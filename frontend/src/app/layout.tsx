import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Offline AI Agent",
  description: "100% local RAG and tool-calling agent powered by Ollama and ChromaDB",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-950 text-slate-100 antialiased">
        {children}
      </body>
    </html>
  );
}
