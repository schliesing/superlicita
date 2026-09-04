"use client";

import { FormEvent, useEffect, useRef, useState } from "react";
import PncpSearch from "./pncp-search";

type Mode = "empresa" | "orgao_publico";
type View = "iago" | "licitacoes" | "planejamento" | "documentos" | "memoria";

type Notice = {
  numero_controle_pncp: string;
  objeto: string;
  orgao: string;
  unidade?: string;
  uasg?: string;
  modalidade?: string;
  valor_estimado?: number;
  data_encerramento?: string;
  link_pncp?: string;
};

type IagoResponse = {
  intent: string;
  understood_as: string;
  answer: string;
  data?: { results?: Notice[] } & Record<string, unknown>;
  sources?: string[];
  warnings?: string[];
  suggested_actions?: string[];
};

type WizardState = {
  id: string;
  document_type: "dfd" | "etp";
  title: string;
  is_complete: boolean;
  next_field?: string;
  next_question?: string;
  progress_percent: number;
  answers: Record<string, string>;
};

type Artifact = { id: string; title: string; status: string; output_keys: Record<string, string> };
type DocumentRecord = { id: string; filename: string; media_type: string; status: string; page_count?: number };
type SearchHit = { chunk_id: string; filename: string; content: string; page_start?: number; score: number };

const nav: { id: View; label: string; detail: string }[] = [
  { id: "iago", label: "Comando", detail: "Pedir e executar" },
  { id: "licitacoes", label: "Licitações", detail: "PNCP e monitores" },
  { id: "planejamento", label: "DFD e ETP", detail: "Wizard completo" },
  { id: "documentos", label: "Arquivos", detail: "Escriba local" },
  { id: "memoria", label: "Memória", detail: "Acervo e RAG" },
];

const quickPrompts = [
  "Busque todos os pregões de serviço de limpeza nos próximos 8 dias úteis",
  "Pesquise jurisprudência do TCU sobre parcelamento do objeto",
  "Busque modelos da AGU para pregão eletrônico de serviços contínuos",
  "Monte um dossiê público do CNPJ 00.394.502/0001-44",
];

function money(value?: number) {
  return value == null
    ? "Não divulgado"
    : new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(value);
}

function dateTime(value?: string) {
  return value
    ? new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" }).format(new Date(value))
    : "Não informada";
}

async function jsonOrError(response: Response) {
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.detail ?? "A operação não pôde ser concluída.");
  return payload;
}

function ResponseView({ response }: { response: IagoResponse }) {
  const notices = response.data?.results ?? [];
  return (
    <section className="response-sheet" aria-live="polite">
      <div className="response-head">
        <span className="protocol">EXECUÇÃO CONCLUÍDA</span>
        <span>{response.intent.replaceAll("_", " ")}</span>
      </div>
      <h2>{response.answer}</h2>
      <p className="understood">Entendido como: {response.understood_as}</p>
      {notices.length > 0 && (
        <div className="notice-ledger">
          {notices.map((notice) => (
            <article className="procurement-row" key={notice.numero_controle_pncp}>
              <div className="procurement-object">
                <span>{notice.modalidade ?? "Modalidade não informada"}</span>
                <h3>{notice.objeto}</h3>
                <p>{notice.orgao}{notice.unidade ? `, ${notice.unidade}` : ""}</p>
              </div>
              <dl>
                <div><dt>UASG</dt><dd>{notice.uasg ?? "Não informada"}</dd></div>
                <div><dt>Valor</dt><dd>{money(notice.valor_estimado)}</dd></div>
                <div><dt>Sessão</dt><dd>{dateTime(notice.data_encerramento)}</dd></div>
              </dl>
              {notice.link_pncp && <a href={notice.link_pncp} target="_blank" rel="noreferrer">Abrir no PNCP</a>}
            </article>
          ))}
        </div>
      )}
      {response.sources && response.sources.length > 0 && (
        <details className="source-list">
          <summary>Fontes consultadas ({response.sources.length})</summary>
          {response.sources.map((source) => <a key={source} href={source} target="_blank" rel="noreferrer">{source}</a>)}
        </details>
      )}
      {response.suggested_actions && response.suggested_actions.length > 0 && (
        <div className="next-actions"><strong>Próximas ações disponíveis</strong>{response.suggested_actions.map((action) => <span key={action}>{action}</span>)}</div>
      )}
      {response.warnings?.map((warning) => <p className="inline-warning" key={warning}>{warning}</p>)}
    </section>
  );
}

function CommandPane({ mode }: { mode: Mode }) {
  const [message, setMessage] = useState(quickPrompts[0]);
  const [response, setResponse] = useState<IagoResponse | null>(null);
  const [audioUrl, setAudioUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const audioRef = useRef<HTMLInputElement>(null);

  async function run(event?: FormEvent) {
    event?.preventDefault();
    if (!message.trim()) return;
    setBusy(true);
    setError("");
    setAudioUrl("");
    try {
      const result = await jsonOrError(await fetch("/api/backend/super-iago/message", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, actor_mode: mode, channel: "web", sender_id: "rafa-web" }),
      }));
      setResponse(result);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Falha ao executar a ordem.");
    } finally {
      setBusy(false);
    }
  }

  async function runAudio(file: File) {
    setBusy(true);
    setError("");
    try {
      const form = new FormData();
      form.append("file", file);
      const result = await jsonOrError(await fetch(`/api/backend/super-iago/audio?actor_mode=${mode}&sender_id=rafa-web`, { method: "POST", body: form }));
      setMessage(result.transcript);
      setResponse(result.answer);
      setAudioUrl(`data:${result.audio_media_type};base64,${result.audio_base64}`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Falha ao processar o áudio.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="command-view">
      <section className="command-sheet">
        <div className="command-intro">
          <h1>O que precisa ser resolvido?</h1>
          <p>Escreva como falaria no WhatsApp. O Super-Iago identifica a tarefa, consulta as fontes e executa a ferramenta.</p>
        </div>
        <form className="command-form" onSubmit={run}>
          <textarea aria-label="Ordem para o Super-Iago" value={message} onChange={(event) => setMessage(event.target.value)} rows={5} />
          <div className="command-controls">
            <button className="primary-action" disabled={busy || !message.trim()}>{busy ? "Executando" : "Executar ordem"}</button>
            <button className="quiet-action" type="button" onClick={() => audioRef.current?.click()} disabled={busy}>Enviar áudio</button>
            <input ref={audioRef} hidden type="file" accept="audio/*" onChange={(event) => event.target.files?.[0] && void runAudio(event.target.files[0])} />
            <span>Modo {mode === "empresa" ? "empresa" : "órgão público"}</span>
          </div>
        </form>
        <div className="quick-commands">
          {quickPrompts.map((prompt) => <button type="button" key={prompt} onClick={() => setMessage(prompt)}>{prompt}</button>)}
        </div>
      </section>
      {busy && <div className="execution-progress"><span /><div><strong>Super-Iago trabalhando</strong><p>Consultando fontes e preparando o resultado.</p></div></div>}
      {error && <p className="form-error" role="alert">{error}</p>}
      {audioUrl && <audio className="audio-reply" controls src={audioUrl}>Seu navegador não reproduz áudio.</audio>}
      {response && <ResponseView response={response} />}
    </div>
  );
}

function PlanningPane() {
  const [type, setType] = useState<"dfd" | "etp">("etp");
  const [title, setTitle] = useState("Aquisição de carvão vegetal");
  const [wizard, setWizard] = useState<WizardState | null>(null);
  const [answer, setAnswer] = useState("");
  const [artifact, setArtifact] = useState<Artifact | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function start(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const state = await jsonOrError(await fetch("/api/backend/planning/sessions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ document_type: type, title, actor_mode: "orgao_publico" }),
      }));
      setWizard(state);
      setArtifact(null);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Falha ao iniciar o documento.");
    } finally { setBusy(false); }
  }

  async function submitAnswer(event: FormEvent) {
    event.preventDefault();
    if (!wizard?.next_field || !answer.trim()) return;
    setBusy(true);
    setError("");
    try {
      const state = await jsonOrError(await fetch(`/api/backend/planning/sessions/${wizard.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ field: wizard.next_field, value: answer }),
      }));
      setWizard(state);
      setAnswer("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Falha ao salvar a resposta.");
    } finally { setBusy(false); }
  }

  async function finalize() {
    if (!wizard) return;
    setBusy(true);
    setError("");
    try {
      const result = await jsonOrError(await fetch(`/api/backend/planning/sessions/${wizard.id}/finalize`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ output_formats: ["md", "docx", "pdf"] }),
      }));
      setArtifact(result);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Falha ao gerar o documento.");
    } finally { setBusy(false); }
  }

  return (
    <div className="tool-view">
      <header className="view-heading"><div><h1>Construir DFD ou ETP</h1><p>Entrevista guiada conforme a base normativa. Nenhuma seção fica escondida.</p></div><span className="review-flag">REVISÃO HUMANA OBRIGATÓRIA</span></header>
      {!wizard ? (
        <form className="start-document" onSubmit={start}>
          <fieldset><legend>Tipo de documento</legend><label><input type="radio" checked={type === "dfd"} onChange={() => setType("dfd")} /> DFD, 8 grupos de informação</label><label><input type="radio" checked={type === "etp"} onChange={() => setType("etp")} /> ETP, 13 elementos</label></fieldset>
          <label>Objeto ou título<input value={title} onChange={(event) => setTitle(event.target.value)} required minLength={3} /></label>
          <button className="primary-action" disabled={busy}>Começar entrevista</button>
        </form>
      ) : (
        <section className="wizard-sheet">
          <div className="wizard-progress"><span style={{ "--wizard-progress": wizard.progress_percent / 100 } as React.CSSProperties} /><strong>{wizard.progress_percent}% concluído</strong><button type="button" onClick={() => { setWizard(null); setArtifact(null); }}>Novo documento</button></div>
          <h2>{wizard.title}</h2>
          {!wizard.is_complete ? (
            <form onSubmit={submitAnswer}>
              <span className="field-code">{wizard.next_field?.replaceAll("_", " ")}</span>
              <label>{wizard.next_question}<textarea value={answer} onChange={(event) => setAnswer(event.target.value)} rows={7} autoFocus /></label>
              <p>Se não se aplicar, informe isso e registre a justificativa.</p>
              <button className="primary-action" disabled={busy || !answer.trim()}>Salvar e continuar</button>
            </form>
          ) : (
            <div className="wizard-complete"><h3>Informações suficientes.</h3><p>O documento pode ser gerado em Markdown, Word e PDF.</p><button className="primary-action" onClick={finalize} disabled={busy}>Gerar documento</button></div>
          )}
          {artifact && <div className="artifact-ready"><strong>{artifact.title}</strong><span>Status: minuta para revisão</span><div>{Object.keys(artifact.output_keys).map((format) => <a key={format} href={`/api/backend/artifacts/${artifact.id}/files/${format}`}>Baixar {format.toUpperCase()}</a>)}</div></div>}
        </section>
      )}
      {error && <p className="form-error" role="alert">{error}</p>}
    </div>
  );
}

function DocumentsPane() {
  const [target, setTarget] = useState<"pdf" | "word">("pdf");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  async function convert(event: FormEvent) {
    event.preventDefault();
    if (!file) return;
    setBusy(true);
    setMessage("");
    try {
      const form = new FormData();
      form.append("file", file);
      const response = await fetch(`/api/backend/documents/convert/${target}`, { method: "POST", body: form });
      if (!response.ok) throw new Error((await response.json().catch(() => ({}))).detail ?? "Conversão falhou.");
      const blob = await response.blob();
      const disposition = response.headers.get("content-disposition") ?? "";
      const filename = disposition.match(/filename="?([^";]+)/)?.[1] ?? `resultado.${target === "pdf" ? "pdf" : "docx"}`;
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = filename;
      anchor.click();
      URL.revokeObjectURL(url);
      setMessage(`${filename} gerado e baixado.`);
    } catch (reason) {
      setMessage(reason instanceof Error ? reason.message : "Falha na conversão.");
    } finally { setBusy(false); }
  }

  return (
    <div className="tool-view">
      <header className="view-heading"><div><h1>Ferramentas do Escriba</h1><p>Processamento local. Arquivos não saem do VPS para conversão.</p></div><span className="local-flag">MOTOR LOCAL</span></header>
      <form className="conversion-bench" onSubmit={convert}>
        <div className="conversion-direction">
          <label><input type="radio" checked={target === "pdf"} onChange={() => setTarget("pdf")} /> Word, planilha ou imagem para PDF</label>
          <label><input type="radio" checked={target === "word"} onChange={() => setTarget("word")} /> PDF para Word editável</label>
        </div>
        <label className="file-drop"><input type="file" onChange={(event) => setFile(event.target.files?.[0] ?? null)} /><strong>{file ? file.name : "Escolher arquivo"}</strong><span>Até 80 MB</span></label>
        <button className="primary-action" disabled={!file || busy}>{busy ? "Convertendo" : "Converter e baixar"}</button>
        {message && <p className="conversion-result" role="status">{message}</p>}
      </form>
      <div className="tool-index"><h2>Operações disponíveis no backend</h2><div><span>Unir e dividir PDF</span><span>Comprimir PDF</span><span>Girar e reordenar páginas</span><span>OCR pesquisável</span><span>Adicionar numeração</span><span>Marca d&apos;água</span><span>PDF para imagem</span><span>Imagem para PDF</span></div></div>
    </div>
  );
}

function MemoryPane() {
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [query, setQuery] = useState("parcelamento do objeto");
  const [hits, setHits] = useState<SearchHit[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function loadDocuments() {
    try { setDocuments(await jsonOrError(await fetch("/api/backend/documents", { cache: "no-store" }))); } catch { setDocuments([]); }
  }
  useEffect(() => { void loadDocuments(); }, []);

  async function upload(file: File) {
    setBusy(true); setError("");
    const form = new FormData(); form.append("file", file);
    try { await jsonOrError(await fetch("/api/backend/documents", { method: "POST", body: form })); await loadDocuments(); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Falha no envio."); }
    finally { setBusy(false); }
  }

  async function search(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError("");
    try { setHits(await jsonOrError(await fetch("/api/backend/search", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ query, top_k: 10 }) }))); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Falha na busca."); }
    finally { setBusy(false); }
  }

  return (
    <div className="tool-view">
      <header className="view-heading"><div><h1>Memória de trabalho</h1><p>Editais, históricos e documentos já executados ficam pesquisáveis com página e origem.</p></div><span>{documents.length} arquivos</span></header>
      <section className="memory-layout">
        <div className="archive-pane"><label className="file-drop compact"><input type="file" onChange={(event) => event.target.files?.[0] && void upload(event.target.files[0])} /><strong>{busy ? "Processando" : "Adicionar ao acervo"}</strong><span>PDF, Word, planilha ou texto</span></label>{documents.map((document) => <div className="document-row" key={document.id}><div><strong>{document.filename}</strong><span>{document.media_type}</span></div><em className={`document-status ${document.status}`}>{document.status}</em></div>)}</div>
        <div className="rag-pane"><form onSubmit={search}><label>Pesquisar no acervo<input value={query} onChange={(event) => setQuery(event.target.value)} /></label><button className="primary-action" disabled={busy}>Buscar evidências</button></form>{hits.map((hit) => <article key={hit.chunk_id}><div><strong>{hit.filename}</strong><span>Página {hit.page_start ?? "não informada"}</span></div><p>{hit.content}</p></article>)}</div>
      </section>
      {error && <p className="form-error" role="alert">{error}</p>}
    </div>
  );
}

export default function SuperIagoWorkspace() {
  const [view, setView] = useState<View>("iago");
  const [mode, setMode] = useState<Mode>("empresa");
  const [online, setOnline] = useState(false);
  useEffect(() => { fetch("/api/backend/super-iago/profile", { cache: "no-store" }).then((response) => setOnline(response.ok)).catch(() => setOnline(false)); }, []);

  return (
    <main className="workspace-shell">
      <aside className="sidebar">
        <div className="wordmark"><span>SI</span><div><strong>Super-Iago</strong><small>Contratações públicas</small></div></div>
        <nav aria-label="Módulos do Super-Iago">{nav.map((item) => <button key={item.id} className={view === item.id ? "active" : ""} onClick={() => setView(item.id)}><strong>{item.label}</strong><span>{item.detail}</span></button>)}</nav>
        <div className="system-state"><span className={online ? "online" : "offline"} /><div><strong>{online ? "Gate disponível" : "Gate indisponível"}</strong><small>{online ? "Backend respondeu agora" : "Verifique a API"}</small></div></div>
      </aside>
      <section className="workspace">
        <header className="workspace-bar"><div><strong>{nav.find((item) => item.id === view)?.label}</strong><span>Ambiente privado de Rafa</span></div><div className="mode-switch" aria-label="Lado da contratação"><button className={mode === "empresa" ? "active" : ""} onClick={() => setMode("empresa")}>Empresa</button><button className={mode === "orgao_publico" ? "active" : ""} onClick={() => setMode("orgao_publico")}>Órgão público</button></div></header>
        <div className="workspace-content">
          {view === "iago" && <CommandPane mode={mode} />}
          {view === "licitacoes" && <PncpSearch />}
          {view === "planejamento" && <PlanningPane />}
          {view === "documentos" && <DocumentsPane />}
          {view === "memoria" && <MemoryPane />}
        </div>
      </section>
    </main>
  );
}
