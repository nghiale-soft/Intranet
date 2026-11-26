"use client";

import { useState, type FormEvent } from "react";
import { amountLabel, request, type Alert, type GraphData, type GraphEdge, type Transfer } from "./api";
import { MoneyGraph } from "./graph";

const emptyGraph: GraphData = { elements: { nodes: [], edges: [] }, meta: { truncated: false } };
const statuses = { matched: "Đã đối soát", one_sided: "Quan sát một phía", needs_review: "Cần đối chiếu" };

function dateBoundary(value: string, followingDay = false) {
  if (!value) return undefined;
  const start = new Date(`${value}T00:00:00+07:00`);
  if (followingDay) start.setUTCDate(start.getUTCDate() + 1);
  return start.toISOString();
}

function formatTime(value: string) {
  return new Intl.DateTimeFormat("vi-VN", { timeZone: "Asia/Ho_Chi_Minh", dateStyle: "short", timeStyle: "short" }).format(new Date(value));
}

export function MoneyFlow() {
  const [caseId, setCaseId] = useState("");
  const [caseName, setCaseName] = useState("Ca Đà Nẵng giả lập");
  const [graph, setGraph] = useState(emptyGraph);
  const [accounts, setAccounts] = useState<GraphData["elements"]["nodes"]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [active, setActive] = useState<Alert | null>(null);
  const [detail, setDetail] = useState<Transfer | null>(null);
  const [focus, setFocus] = useState("");
  const [appliedFocus, setAppliedFocus] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [depth, setDepth] = useState("3");
  const [busy, setBusy] = useState(false);
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");

  async function run(work: () => Promise<void>) {
    setBusy(true);
    setError("");
    setSuccess("");
    try { await work(); }
    catch (e) { setError(e instanceof Error ? e.message : "Thao tác thất bại."); }
    finally { setBusy(false); }
  }

  async function loadAll(id: string) {
    const [data, notices] = await Promise.all([
      request<GraphData>(`/cases/${id}/graph`),
      request<Alert[]>(`/cases/${id}/alerts`),
    ]);
    setGraph(data);
    setAccounts(data.elements.nodes.filter(({data}) => data.accountCode));
    setAlerts(notices);
    setActive(null);
    setDetail(null);
    setFocus("");
    setAppliedFocus("");
    setFrom("");
    setTo("");
  }

  function createCase(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void run(async () => {
      const item = await request<{ id: string }>("/cases", {
        method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({ name: caseName }),
      });
      setCaseId(item.id);
      await loadAll(item.id);
      setSuccess("Đã tạo hồ sơ.");
    });
  }

  function importFiles(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const files = Array.from((form.elements.namedItem("files") as HTMLInputElement).files ?? []);
    if (!files.length) return;
    void run(async () => {
      let imported = 0;
      let duplicate = 0;
      try {
        for (const file of files) {
          const body = new FormData();
          body.set("file", file);
          try {
            const item = await request<{ duplicate: boolean }>(`/cases/${caseId}/imports`, { method: "POST", body });
            if (item.duplicate) duplicate++;
            else imported++;
          } catch (e) {
            throw new Error(`${file.name}: ${e instanceof Error ? e.message : "Nhập thất bại."}`);
          }
        }
        form.reset();
      } finally {
        await loadAll(caseId);
        setSuccess(`Đã nhập ${imported} file mới, bỏ qua ${duplicate} file trùng.`);
      }
    });
  }

  function filterGraph(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void run(async () => {
      const params = new URLSearchParams({ depth });
      if (focus) params.set("focus", focus);
      const start = dateBoundary(from), end = dateBoundary(to, true);
      if (start) params.set("from", start);
      if (end) params.set("to", end);
      setGraph(await request<GraphData>(`/cases/${caseId}/graph?${params}`));
      setAppliedFocus(focus);
      setDetail(null);
      setActive(null);
    });
  }

  function openAlert(alert: Alert) {
    void run(async () => {
      const notice = await request<Alert>(`/cases/${caseId}/alerts/${alert.id}`);
      const data = await request<GraphData>(`/cases/${caseId}/graph?alertId=${notice.id}`);
      setGraph(data);
      setAppliedFocus("");
      setFocus("");
      setFrom("");
      setTo("");
      setDetail(null);
      setActive(notice);
    });
  }

  function openTransfer(edge: GraphEdge) {
    if (busy) return;
    void run(async () => setDetail(await request<Transfer>(`/cases/${caseId}/transfers/${edge.id}`)));
  }

  return (
    <main>
      <header><p className="eyebrow">Intranet QLTT</p><h1>Phân tích dòng tiền</h1><p>Dữ liệu giả lập · XML v0.1</p></header>
      <section aria-label="Hồ sơ và nhập dữ liệu">
        <form onSubmit={createCase}>
          <label>Tên hồ sơ<input value={caseName} onChange={(e) => setCaseName(e.target.value)} required maxLength={160} /></label>
          <button disabled={busy}>Tạo hồ sơ</button>
        </form>
        {caseId && <form onSubmit={importFiles}>
          <label>Chọn sao kê<input type="file" name="files" accept=".xml,text/xml,application/xml" multiple required /></label>
          <button disabled={busy}>Nhập XML</button>
        </form>}
        {busy && <p role="status">Đang xử lý…</p>}
        {success && <p role="status">{success}</p>}
        {error && <p className="error" role="alert">{error}</p>}
      </section>
      {caseId && <div className="workspace">
        <section aria-labelledby="graph-heading">
          <h2 id="graph-heading">Biểu đồ giao dịch</h2>
          <form className="filters" onSubmit={filterGraph}>
            <label>Tài khoản<select value={focus} onChange={e => setFocus(e.target.value)}>
              <option value="">Tất cả tài khoản</option>
              {accounts.map(({data}) => <option key={data.id} value={data.id}>{data.label} · {data.accountCode}</option>)}
            </select></label>
            <label>Từ ngày<input type="date" value={from} onChange={e => setFrom(e.target.value)} /></label>
            <label>Đến ngày<input type="date" value={to} onChange={e => setTo(e.target.value)} /></label>
            <label>Số chặng<input type="number" min={1} max={8} value={depth} onChange={e => setDepth(e.target.value)} /></label>
            <button disabled={busy}>Lọc</button>
          </form>
          {active && <p>Đang hiển thị các giao dịch làm bằng chứng cho cảnh báo đã chọn.</p>}
          {graph.meta.truncated && <p className="error">Kết quả đã đạt giới hạn. Hãy thu hẹp phạm vi.</p>}
          {graph.elements.nodes.length > 0 ? <MoneyGraph graph={graph} focus={appliedFocus} evidence={active?.evidence.map(e => e.id) ?? []} onSelect={openTransfer} />
            : <p>Chưa có giao dịch theo phạm vi đang xem.</p>}
          <p className="legend">Xanh đậm: Có sao kê · Xanh xám: Chỉ có đối ứng · Hình thoi: Chưa xác định</p>
          {graph.elements.edges.length > 0 && <details><summary>Danh sách giao dịch ({graph.elements.edges.length})</summary>
            <ul>{graph.elements.edges.map(({data}) => <li key={data.id}><button className="link" disabled={busy} onClick={() => openTransfer(data)}>{data.reference ?? data.id} · {amountLabel(data.amountMinor, data.currency)} · {formatTime(data.occurredAt)}</button></li>)}</ul>
          </details>}
          {detail && <div className="detail">
            <h3>{detail.reference ?? "Giao dịch"} · {amountLabel(detail.amountMinor, detail.currency)}</h3>
            <p>{formatTime(detail.occurredAt)} · {statuses[detail.reconciliationStatus]}</p>
            <ul>{detail.sources.map(line => <li key={line.sourceId}>
              <a href={`/api/v1/cases/${caseId}/imports/${line.importId}/source`}>{line.filename}</a>
              {" · "}{line.sourceId} · {line.direction === "IN" ? "Ghi Có" : "Ghi Nợ"} · {line.description}
            </li>)}</ul>
          </div>}
        </section>
        <aside><h2>Cảnh báo demo</h2>{alerts.length === 0 && <p>Chưa có cảnh báo.</p>}
          {alerts.map(alert => <button className="alert-card" type="button" key={alert.id} disabled={busy}
            aria-pressed={active?.id === alert.id} onClick={() => openAlert(alert)}>
            <strong>{alert.accountLabel ?? alert.accountCode}</strong><span>{alert.reason}</span>
            <span>{amountLabel(alert.incomingVnd, "VND")} vào · {amountLabel(alert.outgoingVnd, "VND")} ra</span>
          </button>)}
          {active && <p>{active.evidence.map(line => line.reference ?? line.id).join(" · ")}</p>}
        </aside>
      </div>}
    </main>
  );
}
