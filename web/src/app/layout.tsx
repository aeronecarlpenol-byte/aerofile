import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";
import { Sidebar } from "@/components/layout/Sidebar";
import { Toaster } from "react-hot-toast";
import { BRAND } from "@/lib/brand";

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700", "800"],
  variable: "--font-inter",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: BRAND.metadata.title,
  description: BRAND.metadata.description,
  icons: { icon: BRAND.assets.favicon },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`dark ${inter.variable} ${jetbrainsMono.variable}`}>
      <body className="bg-[#05060A] text-[#F1F5F9] font-sans antialiased">
        <div className="flex flex-col md:flex-row min-h-dvh md:h-screen md:overflow-hidden">
          <Sidebar />
          <main className="flex-1 overflow-y-auto bg-[#05060A] pb-20 md:pb-0">
            {children}
          </main>
        </div>
        <Toaster
          position="bottom-right"
          toastOptions={{
            style: {
              background: "#0A1120",
              color: "#F1F5F9",
              border: "1px solid #123E78",
              borderRadius: "10px",
              fontSize: "13px",
              fontFamily: "var(--font-inter), Inter, sans-serif",
            },
            success: { iconTheme: { primary: "#42C8FF", secondary: "#05060A" } },
            error:   { iconTheme: { primary: "#EF4444", secondary: "#F1F5F9" } },
          }}
        />
      </body>
    </html>
  );
}
