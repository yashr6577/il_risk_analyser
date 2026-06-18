import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Risk Report Analyzer | AI-Powered Underwriting Assessment",
  description:
    "Upload risk reports and get instant AI-powered underwriting assessments. Built for Property Insurance, Motor Insurance, Claims Assessment, and Underwriting Teams. Powered by Google Gemini.",
  keywords: [
    "risk analysis",
    "underwriting",
    "insurance",
    "claims assessment",
    "AI analysis",
    "property insurance",
    "motor insurance",
  ],
  authors: [{ name: "Risk Analyzer Team" }],
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link
          rel="preconnect"
          href="https://fonts.gstatic.com"
          crossOrigin="anonymous"
        />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="antialiased">{children}</body>
    </html>
  );
}
