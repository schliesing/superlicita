"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

type Notice = {
  numero_controle_pncp: string;
  objeto: string;
  orgao: string;
  uasg?: string;
  modalidade?: string;
  uf?: string;
  municipio?: string;
  valor_estimado?: number;
  data_abertura?: string;
  data_encerramento?: string;
  situacao_temporal: string;
  dias_ate_encerramento?: number;
  link_pncp?: string;
  matched_groups: string[];
  score: number;
  curation_reasons: string[];
};

type SearchResponse = {
  total_scanned: number;
  total_unique: number;
  total_matched: number;
  awaiting_opening: number;
  receiving_proposals: number;
  closed: number;
  results: Notice[];
  warnings: string[];
};

type Monitor = {
  id: string;
  name: string;
  is_active: boolean;
  run_time: string;
  last_status?: string;
  last_new_count: number;
  last_run_at?: string;
  next_run_at?: string;
  configuration_json: { groups?: { name: string; terms: string[] }[] };
};

type MonitorRun = {
  id: string;
  status: string;
  new_count: number;
  new_results_json: Notice[];
  finished_at?: string;
};

const modalities = [
  [1, "Leilão eletrônico"], [2, "Diálogo competitivo"], [3, "Concurso"],
  [4, "Concorrência eletrônica"], [5, "Concorrência presencial"], [6, "Pregão eletrônico"],
  [7, "Pregão presencial"], [8, "Dispensa"], [9, "Inexigibilidade"],
  [10, "Manifestação de interesse"], [11, "Pré-qualificação"], [12, "Credenciamento"],
  [13, "Leilão presencial"],
] as const;

const isoDate = (date: Date) => [
  date.getFullYear(),
  String(date.getMonth() + 1).padStart(2, "0"),
  String(date.getDate()).padStart(2, "0"),
].join("-");
const formatDate = (value?: string) => value ? new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" }).format(new Date(value)) : "Não informada";
const formatMoney = (value?: number) => value == null ? "Valor não divulgado" : new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(value);

const statusLabel: Record<string, string> = {
  aguardando_abertura: "Aguardando abertura",
  recebendo_propostas: "Recebendo propostas",
  encerrada: "Encerrada",
  sem_cronograma: "Sem cronograma",
};

export default function PncpSearch() {
  const defaults = useMemo(() => {
    const end = new Date();
    const start = new Date();
    start.setDate(start.getDate() - 90);
    return { start: isoDate(start), end: isoDate(end) };
  }, []);
  const [queries, setQueries] = useState("manutenção predial, reforma predial\nar-condicionado, climatização");
  const [start, setStart] = useState(defaults.start);
  const [end, setEnd] = useState(defaults.end);
  const [uf, setUf] = useState("");
  const [includeClosed, setIncludeClosed] = useState(false);
  const [monitorName, setMonitorName] = useState("Monitor PNCP");
  const [runTime, setRunTime] = useState("07:00");
  const [selectedModalities, setSelectedModalities] = useState<number[]>([4, 6, 8, 9, 12]);
  const [monitors, setMonitors] = useState<Monitor[]>([]);
  const [monitorBusy, setMonitorBusy] = useState("");
  const [monitorResults, setMonitorResults] = useState<{ name: string; run: MonitorRun } | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [data, setData] = useState<SearchResponse | null>(null);

  async function loadMonitors() {
    const response = await fetch("/api/pncp-monitors", { cache: "no-store" });
    if (response.ok) setMonitors(await response.json());
  }

  useEffect(() => {
    void loadMonitors();
    const refresh = window.setInterval(() => void loadMonitors(), 15000);
    return () => window.clearInterval(refresh);
  }, []);

  function groupsFromInput() {
    return queries.split("\n").map((line) => line.trim()).filter(Boolean).map((line, index) => ({
      name: `Busca ${index + 1}`,
      terms: line.split(",").map((term) => term.trim()).filter(Boolean),
      match_mode: "any",
    }));
  }

  function toggleModality(code: number) {
    setSelectedModalities((current) => current.includes(code)
      ? current.filter((item) => item !== code)
      : [...current, code]);
  }

  async function search(event: FormEvent) {
    event.preventDefault();
    const groups = groupsFromInput();
    if (!groups.length || !selectedModalities.length) return setError("Informe uma busca e uma modalidade.");
    setLoading(true);
    setError("");
    try {
      const response = await fetch("/api/pncp-search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          groups,
          start,
          end,
          uf: uf || null,
          modality_codes: selectedModalities,
          include_closed: includeClosed,
          pages_per_modality: 3,
          page_size: 200,
          limit: 50,
        }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail ?? "Não foi possível pesquisar o PNCP.");
      setData(payload);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Falha inesperada na pesquisa.");
    } finally {
      setLoading(false);
    }
  }

  async function saveMonitor() {
    const groups = groupsFromInput();
    if (!groups.length || !monitorName.trim() || !selectedModalities.length) return setError("Informe nome, palavras-chave e modalidade.");
    setMonitorBusy("create");
    setError("");
    try {
      const response = await fetch("/api/pncp-monitors", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ monitor: {
          name: monitorName.trim(), groups, run_time: runTime, is_active: true,
          modality_codes: selectedModalities,
          uf: uf || null, include_closed: includeClosed, lookback_days: 90,
          pages_per_modality: 3, page_size: 200, limit: 100,
        }}),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail ?? "Não foi possível criar o monitor.");
      await loadMonitors();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Falha ao criar monitor.");
    } finally {
      setMonitorBusy("");
    }
  }

  async function toggleMonitor(monitor: Monitor) {
    setMonitorBusy(monitor.id);
    const response = await fetch("/api/pncp-monitors", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: monitor.id, is_active: !monitor.is_active }),
    });
    if (!response.ok) setError("Não foi possível alterar o monitor.");
    await loadMonitors();
    setMonitorBusy("");
  }

  async function runMonitor(id: string) {
    setMonitorBusy(id);
    const response = await fetch("/api/pncp-monitors", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "run", id }),
    });
    if (!response.ok) setError("Não foi possível iniciar a execução.");
    await loadMonitors();
    setMonitorBusy("");
  }

  async function viewMonitorResults(monitor: Monitor) {
    setMonitorBusy(monitor.id);
    const response = await fetch(`/api/pncp-monitors?monitor_id=${monitor.id}`, { cache: "no-store" });
    if (response.ok) {
      const runs: MonitorRun[] = await response.json();
      const completed = runs.find((run) => run.status === "completed");
      if (completed) setMonitorResults({ name: monitor.name, run: completed });
      else setError("Este monitor ainda não concluiu uma execução.");
    } else setError("Não foi possível carregar as novidades.");
    setMonitorBusy("");
  }

  return (
    <section className="pncp" id="busca-pncp">
      <div className="pncp-heading">
        <h1>Busca operacional no PNCP</h1>
        <p>Cada linha é uma busca independente; separe sinônimos por vírgula. O ranking privilegia aderência e oportunidades ainda acionáveis.</p>
      </div>
      <form onSubmit={search}>
        <label className="wide">Palavras-chave
          <textarea value={queries} onChange={(event) => setQueries(event.target.value)} rows={4} />
        </label>
        <label>Publicados desde<input type="date" value={start} onChange={(event) => setStart(event.target.value)} required /></label>
        <label>Até<input type="date" value={end} onChange={(event) => setEnd(event.target.value)} required /></label>
        <label>UF<input value={uf} onChange={(event) => setUf(event.target.value.toUpperCase().slice(0, 2))} placeholder="Todas" /></label>
        <fieldset className="modality-picker wide">
          <legend>Modalidades consultadas</legend>
          {modalities.map(([code, label]) => <label key={code}>
            <input type="checkbox" checked={selectedModalities.includes(code)} onChange={() => toggleModality(code)} />
            {label}
          </label>)}
        </fieldset>
        <label className="check"><input type="checkbox" checked={includeClosed} onChange={(event) => setIncludeClosed(event.target.checked)} /> Incluir encerradas</label>
        <button type="submit" disabled={loading}>{loading ? "Consultando modalidades…" : "Pesquisar editais"}</button>
      </form>
      <div className="monitor-create">
        <div>
          <strong>Transformar esta busca em monitor diário</strong>
          <span>Usa sempre os últimos 90 dias de publicações e destaca o que for novo.</span>
        </div>
        <input aria-label="Nome do monitor" value={monitorName} onChange={(event) => setMonitorName(event.target.value)} />
        <input aria-label="Horário diário" type="time" value={runTime} onChange={(event) => setRunTime(event.target.value)} />
        <button type="button" onClick={saveMonitor} disabled={monitorBusy === "create"}>
          {monitorBusy === "create" ? "Salvando…" : "Criar e ligar"}
        </button>
      </div>
      {monitors.length > 0 && <div className="monitors">
        <div className="monitors-title"><h3>Monitores diários</h3><span>Horário de Brasília</span></div>
        {monitors.map((monitor) => <div className="monitor-row" key={monitor.id}>
          <div className="monitor-info">
            <strong>{monitor.name}</strong>
            <span>{monitor.configuration_json.groups?.flatMap((group) => group.terms).join(" · ")}</span>
            <small>
              Diário às {monitor.run_time}
              {monitor.last_run_at ? ` · Última execução ${formatDate(monitor.last_run_at)}` : " · Aguardando primeira execução"}
              {monitor.last_run_at ? ` · ${monitor.last_new_count} novo(s)` : ""}
            </small>
          </div>
          <div className="monitor-actions">
            <button className="run-now" type="button" onClick={() => viewMonitorResults(monitor)} disabled={monitorBusy === monitor.id}>Ver novidades</button>
            <button className="run-now" type="button" onClick={() => runMonitor(monitor.id)} disabled={monitorBusy === monitor.id}>Executar agora</button>
          </div>
          <label className="switch">
            <input type="checkbox" checked={monitor.is_active} onChange={() => toggleMonitor(monitor)} disabled={monitorBusy === monitor.id} />
            <span className="slider" />
            <em>{monitor.is_active ? "Ligado" : "Desligado"}</em>
          </label>
        </div>)}
        {monitorResults && <div className="monitor-results">
          <div className="monitors-title">
            <h3>Novidades: {monitorResults.name}</h3>
            <span>{monitorResults.run.finished_at ? formatDate(monitorResults.run.finished_at) : ""}</span>
          </div>
          <div className="results">
            {monitorResults.run.new_results_json.map((notice) => <article className="notice" key={notice.numero_controle_pncp}>
              <div className="notice-top"><span className={`badge ${notice.situacao_temporal}`}>{statusLabel[notice.situacao_temporal]}</span><span className="score">Aderência {notice.score.toFixed(0)}</span></div>
              <h3>{notice.objeto}</h3>
              <p className="agency">{notice.orgao}{notice.uasg ? ` · UASG ${notice.uasg}` : ""}{notice.municipio ? ` · ${notice.municipio}/${notice.uf}` : ""}</p>
              <dl><div><dt>Valor estimado</dt><dd>{formatMoney(notice.valor_estimado)}</dd></div><div><dt>Encerramento</dt><dd>{formatDate(notice.data_encerramento)}</dd></div></dl>
              {notice.link_pncp && <a href={notice.link_pncp} target="_blank" rel="noreferrer">Abrir contratação no PNCP</a>}
            </article>)}
            {!monitorResults.run.new_results_json.length && <p className="empty">Nenhuma contratação nova nesta execução.</p>}
          </div>
        </div>}
      </div>}
      {error && <p className="error">{error}</p>}
      {data && <div className="search-output">
        <div className="summary">
          <span><strong>{data.total_matched}</strong> aderentes</span>
          <span><strong>{data.receiving_proposals}</strong> recebendo propostas</span>
          <span><strong>{data.awaiting_opening}</strong> aguardando abertura</span>
          <span><strong>{data.total_unique}</strong> analisadas</span>
        </div>
        {data.warnings.map((warning) => <p className="warning" key={warning}>{warning}</p>)}
        <div className="results">
          {data.results.map((notice) => <article className="notice" key={notice.numero_controle_pncp}>
            <div className="notice-top">
              <span className={`badge ${notice.situacao_temporal}`}>{statusLabel[notice.situacao_temporal]}</span>
              <span className="score">Aderência {notice.score.toFixed(0)}</span>
            </div>
            <h3>{notice.objeto}</h3>
            <p className="agency">{notice.orgao}{notice.uasg ? ` · UASG ${notice.uasg}` : ""}{notice.municipio ? ` · ${notice.municipio}/${notice.uf}` : ""}</p>
            <dl>
              <div><dt>Valor estimado</dt><dd>{formatMoney(notice.valor_estimado)}</dd></div>
              <div><dt>Abertura</dt><dd>{formatDate(notice.data_abertura)}</dd></div>
              <div><dt>Encerramento</dt><dd>{formatDate(notice.data_encerramento)}</dd></div>
              <div><dt>Modalidade</dt><dd>{notice.modalidade ?? "Não informada"}</dd></div>
            </dl>
            <p className="why">{notice.curation_reasons.slice(0, 3).join(" · ")}</p>
            {notice.link_pncp && <a href={notice.link_pncp} target="_blank" rel="noreferrer">Abrir contratação no PNCP</a>}
          </article>)}
          {!data.results.length && <p className="empty">Nenhum edital aderente foi encontrado neste recorte.</p>}
        </div>
      </div>}
    </section>
  );
}
