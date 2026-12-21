import type { MetadataRoute } from "next";

// Permite "Instalar app" / "Adicionar à tela inicial" no celular.
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Anderson Finance",
    short_name: "A. Finance",
    description:
      "Controle financeiro com dashboard, gráficos e relatórios com IA.",
    start_url: "/",
    display: "standalone",
    background_color: "#0D0F0E",
    theme_color: "#0D0F0E",
    lang: "pt-BR",
    icons: [
      {
        src: "/icons/icon-192.png",
        sizes: "192x192",
        type: "image/png",
        purpose: "any",
      },
      {
        src: "/icons/icon-512.png",
        sizes: "512x512",
        type: "image/png",
        purpose: "any",
      },
      {
        src: "/icons/icon-512.png",
        sizes: "512x512",
        type: "image/png",
        purpose: "maskable",
      },
    ],
  };
}
