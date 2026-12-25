import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { headers } from "next/headers";
import "./globals.css";
import "./app.css";
import "./app-v2.css";
import "./feedback.css";
import "./waitlist.css";
import "./fixed-goal.css";
import "./mobile-compact.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export async function generateMetadata(): Promise<Metadata> {
  const h = await headers(); const host = h.get("host") || "chaeum.kr"; const protocol = host.includes("localhost") ? "http" : "https"; const image = `${protocol}://${host}/og.png`;
  const title = "채움 — 오늘 부족한 만큼, 딱 맞는 저녁"; const description = "오늘 먹은 음식을 분석하고 부족한 영양소에 맞춘 저녁을 추천받으세요.";
  return { title, description, icons:{icon:"/favicon.svg"}, openGraph:{title,description,images:[image]}, twitter:{card:"summary_large_image",title,description,images:[image]} };
}

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="ko">
      <body
        className={`${geistSans.variable} ${geistMono.variable} antialiased`}
      >
        {children}
      </body>
    </html>
  );
}
