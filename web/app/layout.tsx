import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Super-Iago",
  description: "Assistente operacional para contratações públicas",
};

const direction = {
  thesis: "Uma mesa de processo ativa, não um dashboard de cartões genéricos.",
  ownWorld: "Papel técnico frio, tinta azul profunda, índices cobalto e linhas de protocolo.",
  story: "Rafa escolhe o lado da contratação, dá uma ordem, acompanha a execução e usa o resultado.",
  firstViewport: "Navegação compacta à esquerda, comando central dominante e estado operacional à direita.",
  form: "Dossiê operacional, terceira direção do seed 7b434777.",
  finish: "unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, and DESIGN.md",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="pt-BR">
      <body>
        <script
          id="impeccable-direction"
          type="application/json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(direction) }}
        />
        {children}
      </body>
    </html>
  );
}
