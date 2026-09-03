import PncpSearch from "./pncp-search";

const modules = [
  ["Acervo", "Importe editais, processos, normas, planilhas e documentos empresariais."],
  ["Pesquisa", "Busca híbrida por significado e termos exatos, sempre com página e origem."],
  ["Produção", "Gere minutas em Markdown, DOCX e PDF a partir de fatos e evidências."],
  ["Fornecedores", "Consolide CNPJ, sanções, contratos anteriores e documentos de habilitação."],
  ["Oportunidades", "Monitore PNCP e Compras.gov.br com filtros por objeto, região e perfil."],
  ["Auditoria", "Registre fontes, versões, lacunas, alertas e aprovação humana."],
];

export default function Home() {
  return (
    <main>
      <header className="topbar">
        <div className="brand"><span>LC</span> LicitaCore</div>
        <div className="status"><i /> Ambiente privado</div>
      </header>
      <section className="hero">
        <p className="eyebrow">CENTRAL DE CONTRATAÇÕES PÚBLICAS</p>
        <h1>Pesquisa, memória e documentos com rastreabilidade.</h1>
        <p className="lead">
          Um núcleo operacional para trabalhar dos dois lados da licitação: Administração e empresa.
        </p>
        <div className="actions">
          <a href="http://localhost:8000/docs" className="primary">Abrir API</a>
          <a href="http://localhost:8000/api/v1/sources" className="secondary">Ver fontes</a>
        </div>
      </section>
      <PncpSearch />
      <section className="grid">
        {modules.map(([title, description], index) => (
          <article key={title}>
            <span className="number">0{index + 1}</span>
            <h2>{title}</h2>
            <p>{description}</p>
          </article>
        ))}
      </section>
      <footer>
        <span>Minutas exigem revisão humana.</span>
        <span>Fontes oficiais • Evidências citáveis • Histórico preservado</span>
      </footer>
    </main>
  );
}
