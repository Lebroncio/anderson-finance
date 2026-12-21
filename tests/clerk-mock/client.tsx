"use client";
/*
 * MODO DE TESTE LOCAL: substitui o "@clerk/nextjs" (componentes do navegador).
 * Veja tests/clerk-mock/server.ts.
 */
import type { ReactNode } from "react";

const currentUserId = () =>
  typeof document === "undefined"
    ? null
    : (document.cookie.match(/(?:^|; )e2e_user=([^;]*)/)?.[1] ?? null);

export const ClerkProvider = ({ children }: { children: ReactNode }) => (
  <>{children}</>
);

export const SignInButton = ({ children }: { children: ReactNode }) => (
  <>{children}</>
);

export const UserButton = () => (
  <span className="text-sm text-muted-foreground">
    {currentUserId() ?? "Usuário de teste"}
  </span>
);

export const useUser = () => {
  const id = currentUserId();
  return {
    isLoaded: true,
    user: id
      ? {
          id,
          emailAddresses: [{ emailAddress: `${id}@teste.local` }],
          publicMetadata: {} as Record<string, unknown>,
        }
      : null,
  };
};
