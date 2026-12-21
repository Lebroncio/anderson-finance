import path from "node:path";
import { fileURLToPath } from "node:url";

const dir = path.dirname(fileURLToPath(import.meta.url));

// Modo de teste local (tests/clerk-mock): troca o Clerk por um login falso.
// Só para os testes automatizados; o build falha se alguém ligar isso num deploy.
const clerkMock = process.env.CLERK_MOCK === "1";
if (clerkMock && (process.env.VERCEL || process.env.CI_DEPLOY)) {
  throw new Error("CLERK_MOCK não pode ser usado em deploy.");
}

/** @type {import('next').NextConfig} */
const securityHeaders = [
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  {
    key: "Strict-Transport-Security",
    value: "max-age=63072000; includeSubDomains; preload",
  },
  {
    key: "Permissions-Policy",
    value: "camera=(), microphone=(), geolocation=()",
  },
];

const nextConfig = {
  poweredByHeader: false,
  // O Prisma (engine "client") carrega um .wasm em tempo de execução;
  // sem isto a Vercel não o empacota junto com as funções do servidor.
  outputFileTracingIncludes: {
    "/*": ["./node_modules/.prisma/client/**/*"],
    "/**/*": ["./node_modules/.prisma/client/**/*"],
  },
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
  webpack: (config) => {
    if (clerkMock) {
      config.resolve.alias = {
        ...config.resolve.alias,
        "@clerk/nextjs/server$": path.join(dir, "tests/clerk-mock/server.ts"),
        "@clerk/nextjs$": path.join(dir, "tests/clerk-mock/client.tsx"),
        "@clerk/themes$": path.join(dir, "tests/clerk-mock/themes.ts"),
      };
    }
    return config;
  },
};

export default nextConfig;
