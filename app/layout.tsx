import type { Metadata, Viewport } from "next";
import "@fontsource/mulish/400.css";
import "@fontsource/mulish/600.css";
import "@fontsource/mulish/700.css";
import "./globals.css";
import { ClerkProvider } from "@clerk/nextjs";
import { dark } from "@clerk/themes";
import { Toaster } from "sonner";

export const metadata: Metadata = {
  title: "Anderson Finance",
  description:
    "Controle financeiro pessoal com dashboard, gráficos e relatórios com IA.",
  appleWebApp: { capable: true, title: "Anderson Finance" },
};

export const viewport: Viewport = {
  themeColor: "#0D0F0E",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="pt-BR">
      <body className="dark font-mulish antialiased">
        <ClerkProvider
          appearance={{
            baseTheme: dark,
          }}
        >
          <div className="flex h-full flex-col overflow-y-auto lg:overflow-hidden">
            {children}
          </div>
        </ClerkProvider>

        <Toaster />
      </body>
    </html>
  );
}
