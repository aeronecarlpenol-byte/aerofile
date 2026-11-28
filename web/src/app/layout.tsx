import type { Metadata } from "next";
import "./globals.css";
import { Sidebar } from "@/components/layout/Sidebar";
import { Toaster } from "react-hot-toast";

export const metadata: Metadata = {
  title: "UNIFILE — Unity of Files",
  description: "ONE PLATFORM. EVERY FILE. Universal file management and conversion by Aerone Carl P. Peñol.",
  icons: { icon: "/favicon.ico" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <head>
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="bg-[#05060A] text-[#F1F5F9] antialiased">
        <div className="flex flex-col md:flex-row h-screen overflow-hidden">
          <Sidebar />
          <main className="flex-1 overflow-y-auto bg-[#05060A]">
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
              fontFamily: "Inter, sans-serif",
            },
            success: { iconTheme: { primary: "#42C8FF", secondary: "#05060A" } },
            error:   { iconTheme: { primary: "#EF4444", secondary: "#F1F5F9" } },
          }}
        />
      </body>
    </html>
  );
}
