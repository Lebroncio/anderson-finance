/*
 * MODO DE TESTE LOCAL: substitui o "@clerk/nextjs/server".
 *
 * O ambiente onde o projeto foi testado não alcança os servidores do Clerk,
 * então os testes automatizados usam este módulo no lugar do Clerk de verdade.
 * Ele só entra no build com CLERK_MOCK=1 (veja next.config.mjs), e o build
 * recusa essa variável em deploy (Vercel). Nunca use em produção.
 *
 * O usuário "logado" vem do cookie e2e_user. Os planos ficam no arquivo
 * apontado por CLERK_MOCK_USERS_FILE, que só o script de teste escreve.
 */
import { cookies } from "next/headers";
import { NextResponse } from "next/server";

type MockUser = {
  id: string;
  firstName: string;
  emailAddresses: { emailAddress: string }[];
  publicMetadata: Record<string, unknown>;
  privateMetadata: Record<string, unknown>;
};

// getBuiltinModule evita que o webpack tente empacotar o "fs" no middleware (edge).
const loadFs = () =>
  (
    process as unknown as {
      getBuiltinModule: (name: string) => typeof import("fs");
    }
  ).getBuiltinModule("fs");
const usersFile = () =>
  process.env.CLERK_MOCK_USERS_FILE ?? "/tmp/clerk-mock-users.json";

const readUsers = (): Record<string, MockUser> => {
  const fs = loadFs();
  try {
    return JSON.parse(fs.readFileSync(usersFile(), "utf8"));
  } catch {
    return {};
  }
};

const toUser = (id: string, stored?: Partial<MockUser>): MockUser => ({
  id,
  firstName: stored?.firstName ?? id,
  emailAddresses: stored?.emailAddresses ?? [
    { emailAddress: `${id}@teste.local` },
  ],
  publicMetadata: stored?.publicMetadata ?? {},
  privateMetadata: stored?.privateMetadata ?? {},
});

export const auth = async () => {
  const userId = (await cookies()).get("e2e_user")?.value || null;
  return { userId };
};

export const clerkClient = async () => ({
  users: {
    getUser: async (id: string) => toUser(id, readUsers()[id]),
    updateUser: async (
      id: string,
      data: Pick<MockUser, "publicMetadata" | "privateMetadata">,
    ) => {
      const fs = loadFs();
      const users = readUsers();
      users[id] = { ...toUser(id, users[id]), ...data };
      fs.writeFileSync(usersFile(), JSON.stringify(users, null, 2));
      return users[id];
    },
  },
});

export const clerkMiddleware = () => () => NextResponse.next();
