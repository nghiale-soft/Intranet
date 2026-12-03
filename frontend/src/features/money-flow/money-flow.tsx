"use client";

import { useEffect, useMemo, useState, type FormEvent } from "react";
import { EdmsShell, type MoneyFlowView } from "../../components/EdmsShell";
import { AntBookIcon, CriterionStatusTag } from "./AntIcons";
import { ChatbotDrawer } from "./ChatbotDrawer";
import { RebuildNetworksModal } from "./RebuildNetworksModal";
import { ReEvaluateModal } from "./ReEvaluateModal";
import {
  amountLabel,
  apiUrl,
  request,
  type Alert,
  type AlertCluster,
  type GraphData,
  type GraphEdge,
  type GraphNode,
  type NetworkCluster,
  type PaymentVoucher,
  type Transfer,
} from "./api";
import { MoneyGraph, type AggregatedEdge } from "./graph";

const emptyGraph: GraphData = { elements: { nodes: [], edges: [] }, meta: { truncated: false } };
const statuses = { matched: "Đã đối soát", one_sided: "Quan sát một phía", needs_review: "Cần đối chiếu" };
const BANK_FILTERS = [
  { code: "ALL", label: "Tất cả Big 4" },
  { code: "VTB", label: "VietinBank" },
  { code: "VCB", label: "Vietcombank" },
  { code: "BIDV", label: "BIDV" },
  { code: "AGRIBANK", label: "Agribank" },
];

function dateBoundary(value: string, followingDay = false) {
  if (!value) return undefined;
  const start = new Date(`${value}T00:00:00+07:00`);
  if (followingDay) start.setUTCDate(start.getUTCDate() + 1);
  return start.toISOString();
}

function formatTime(value: string) {
  return new Intl.DateTimeFormat("vi-VN", {
    timeZone: "Asia/Ho_Chi_Minh",
    dateStyle: "short",
    timeStyle: "short",
  }).format(new Date(value));
}

export function MoneyFlow() {
  const [caseId, setCaseId] = useState("");
  const [caseName, setCaseName] = useState("Hồ sơ 132 Chứng từ Big 4 (PDF)");
  const [graph, setGraph] = useState(emptyGraph);
  const [accounts, setAccounts] = useState<GraphData["elements"]["nodes"]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [clusters, setClusters] = useState<AlertCluster[]>([]);
  const [reEvalOpen, setReEvalOpen] = useState(false);
  const [vouchers, setVouchers] = useState<PaymentVoucher[]>([]);
  const [selectedVoucher, setSelectedVoucher] = useState<PaymentVoucher | null>(null);
  const [pdfModal, setPdfModal] = useState<{ title: string; previewUrl: string; url: string; downloadUrl: string } | null>(null);
  const [pendingImports, setPendingImports] = useState<
    {
      file: File;
      filename: string;
      duplicate: boolean;
      vouchers: Omit<PaymentVoucher, "id" | "fileId" | "filename">[];
    }[]
  >([]);
  const [bankFilter, setBankFilter] = useState("ALL");
  const [voucherQuery, setVoucherQuery] = useState("");
  const [txQuery, setTxQuery] = useState("");
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [selectedEdgeGroup, setSelectedEdgeGroup] = useState<AggregatedEdge | null>(null);
  const [active, setActive] = useState<Alert | null>(null);
  const [detail, setDetail] = useState<Transfer | null>(null);
  const [focus, setFocus] = useState("");
  const [appliedFocus, setAppliedFocus] = useState("");
  const [graphScopeLabel, setGraphScopeLabel] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [depth, setDepth] = useState("3");
  const [busy, setBusy] = useState(false);
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");
  const [tab, setTab] = useState<MoneyFlowView>("graph");

  const nodeById = useMemo(() => {
    const map = new Map<string, GraphNode>();
    for (const n of graph.elements.nodes) map.set(n.data.id, n.data);
    return map;
  }, [graph.elements.nodes]);

  const alertAccountCodes = useMemo(() => alerts.map((a) => a.accountCode), [alerts]);
  const evidenceIds = useMemo(() => active?.evidence.map((e) => e.id) ?? [], [active]);

  const filteredVouchers = useMemo(() => {
    const q = voucherQuery.trim().toLowerCase();
    return vouchers.filter((v) => {
      if (bankFilter !== "ALL" && v.debitBankCode !== bankFilter) return false;
      if (!q) return true;
      return (
        v.voucherNo.toLowerCase().includes(q) ||
        (v.debitName ?? "").toLowerCase().includes(q) ||
        (v.creditName ?? "").toLowerCase().includes(q) ||
        v.debitAccount.toLowerCase().includes(q) ||
        v.creditAccount.toLowerCase().includes(q)
      );
    });
  }, [vouchers, bankFilter, voucherQuery]);

  const filteredEdges = useMemo(() => {
    const q = txQuery.trim().toLowerCase();
    if (!q) return graph.elements.edges;
    return graph.elements.edges.filter(({ data }) => {
      const s = nodeById.get(data.source)?.label ?? "";
      const t = nodeById.get(data.target)?.label ?? "";
      return (data.reference ?? "").toLowerCase().includes(q) || s.toLowerCase().includes(q) || t.toLowerCase().includes(q);
    });
  }, [graph.elements.edges, nodeById, txQuery]);

  async function run(work: () => Promise<void>) {
    setBusy(true);
    setError("");
    setSuccess("");
    try {
      await work();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Thao tác thất bại.");
    } finally {
      setBusy(false);
    }
  }

  const [networks, setNetworks] = useState<NetworkCluster[]>([]);
  const [activeNetworkId, setActiveNetworkId] = useState<string>("ALL");
  const [graphViewMode, setGraphViewMode] = useState<"list" | "canvas">("list");
  const [netQuery, setNetQuery] = useState("");
  const [netFilter, setNetFilter] = useState<"all" | "suspect" | "clean">("all");
  const [netPage, setNetPage] = useState(1);
  const [graphBankFilter, setGraphBankFilter] = useState<string>("ALL");
  const [graphMinAmount, setGraphMinAmount] = useState<string>("");
  const [rebuildOpen, setRebuildOpen] = useState(false);
  const [alertSubTab, setAlertSubTab] = useState<"accounts" | "clusters">("accounts");
  const [alertSevFilter, setAlertSevFilter] = useState<"all" | "HIGH" | "MEDIUM">("all");
  const [alertQuery, setAlertQuery] = useState("");
  const [alertPage, setAlertPage] = useState(1);
  const [alertDetailOpen, setAlertDetailOpen] = useState(false);

  const filteredAlerts = useMemo(() => {
    const q = alertQuery.trim().toLowerCase();
    return alerts.filter((a) => {
      if (alertSevFilter === "HIGH" && a.severity !== "HIGH") return false;
      if (alertSevFilter === "MEDIUM" && a.severity === "HIGH") return false;
      if (!q) return true;
      return (
        (a.accountLabel ?? "").toLowerCase().includes(q) ||
        a.accountCode.toLowerCase().includes(q) ||
        a.reason.toLowerCase().includes(q)
      );
    });
  }, [alerts, alertSevFilter, alertQuery]);

  const alertTotalPages = Math.max(1, Math.ceil(filteredAlerts.length / 10));
  const pagedAlerts = useMemo(
    () => filteredAlerts.slice((alertPage - 1) * 10, alertPage * 10),
    [filteredAlerts, alertPage],
  );

  const filteredClusters = useMemo(() => {
    const q = alertQuery.trim().toLowerCase();
    if (!q) return clusters;
    return clusters.filter(
      (c) =>
        c.hubName.toLowerCase().includes(q) ||
        c.memberNames.some((m) => m.toLowerCase().includes(q)),
    );
  }, [clusters, alertQuery]);

  const clusterTotalPages = Math.max(1, Math.ceil(filteredClusters.length / 10));
  const pagedClusters = useMemo(
    () => filteredClusters.slice((alertPage - 1) * 10, alertPage * 10),
    [filteredClusters, alertPage],
  );

  const filteredNetworks = useMemo(() => {
    const q = netQuery.trim().toLowerCase();
    return networks.filter((n) => {
      if (netFilter === "suspect" && n.isClean) return false;
      if (netFilter === "clean" && !n.isClean) return false;
      if (!q) return true;
      return n.label.toLowerCase().includes(q) || n.title.toLowerCase().includes(q) || n.patternType.toLowerCase().includes(q);
    });
  }, [networks, netQuery, netFilter]);

  const netTotalPages = Math.max(1, Math.ceil(filteredNetworks.length / 10));
  const pagedNetworks = useMemo(
    () => filteredNetworks.slice((netPage - 1) * 10, netPage * 10),
    [filteredNetworks, netPage],
  );

  async function loadAll(id: string) {
    const [data, notices, clusterList, voucherList, netRes] = await Promise.all([
      request<GraphData>(`/cases/${id}/graph`),
      request<Alert[]>(`/cases/${id}/alerts`),
      request<AlertCluster[]>(`/cases/${id}/alert-clusters`),
      request<PaymentVoucher[]>(`/cases/${id}/vouchers`),
      request<{ networks: NetworkCluster[] }>(`/cases/${id}/networks`),
    ]);
    const nets = netRes.networks ?? [];
    setNetworks(nets);
    setAccounts(data.elements.nodes.filter(({ data: d }) => d.accountCode));
    setAlerts(notices);
    setClusters(clusterList);
    setVouchers(voucherList);
    setSelectedVoucher(voucherList[0] ?? null);
    setSelectedNode(null);
    setSelectedEdgeGroup(null);
    setDetail(null);
    setActive(notices[0] ?? null);
    setAlertDetailOpen(false);
    setAlertPage(1);
    if (nets.length > 1) {
      const first = nets[0];
      setActiveNetworkId(first.id);
      const netGraph = await request<GraphData>(
        `/cases/${id}/graph?networkAccounts=${encodeURIComponent(first.accountIds.join(","))}`,
      );
      setGraph(netGraph);
      setGraphScopeLabel(first.label);
    } else {
      setActiveNetworkId("ALL");
      setGraph(data);
      setGraphScopeLabel("");
    }
    setFocus("");
    setAppliedFocus("");
    setFrom("");
    setTo("");
  }

  function createCase(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void run(async () => {
      const item = await request<{ id: string }>("/cases", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: caseName }),
      });
      setCaseId(item.id);
      await loadAll(item.id);
      setSuccess("Đã tạo hồ sơ mới.");
    });
  }

  function seedVouchersDemo() {
    void run(async () => {
      const item = await request<{ id: string; imported: number }>("/cases/demo-vouchers", { method: "POST" });
      setCaseId(item.id);
      await loadAll(item.id);
      setTab("graph");
      setSuccess(`Đã nạp ${item.imported} tờ Ủy nhiệm chi PDF Big 4.`);
    });
  }

  useEffect(() => {
    seedVouchersDemo();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function previewImportFiles(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const files = Array.from((form.elements.namedItem("files") as HTMLInputElement).files ?? []);
    if (!files.length) return;
    void run(async () => {
      const previews: typeof pendingImports = [];
      for (const file of files) {
        const body = new FormData();
        body.set("file", file);
        const item = await request<{
          filename: string;
          duplicate: boolean;
          vouchers: Omit<PaymentVoucher, "id" | "fileId" | "filename">[];
        }>(`/cases/${caseId}/imports/preview`, { method: "POST", body });
        previews.push({ file, filename: item.filename, duplicate: item.duplicate, vouchers: item.vouchers });
      }
      setPendingImports(previews);
      form.reset();
    });
  }

  function confirmSaveImports() {
    if (!pendingImports.length) return;
    void run(async () => {
      let imported = 0;
      let duplicate = 0;
      for (const item of pendingImports) {
        const body = new FormData();
        body.set("file", item.file);
        const res = await request<{ duplicate: boolean }>(`/cases/${caseId}/imports`, { method: "POST", body });
        if (res.duplicate) duplicate++;
        else imported++;
      }
      setPendingImports([]);
      await loadAll(caseId);
      setTab("graph");
      setSuccess(`Đã xác nhận lưu ${imported} chứng từ mới vào DB${duplicate ? `, bỏ qua ${duplicate} file trùng` : ""}.`);
    });
  }

  function resetDemoData() {
    if (!caseId) return;
    void run(async () => {
      const res = await request<{ removed: number }>(`/cases/${caseId}/reset-demo`, { method: "POST" });
      setPendingImports([]);
      await loadAll(caseId);
      setSuccess(
        res.removed > 0
          ? `Đã xóa ${res.removed} chứng từ nhập thêm và khôi phục dữ liệu mẫu gốc.`
          : "Hồ sơ đang ở trạng thái dữ liệu mẫu gốc (chưa có chứng từ nhập thêm).",
      );
    });
  }

  function selectNetwork(
    net: NetworkCluster | null,
    bankOverride?: string,
    minAmtOverride?: string,
    fromOverride?: string,
    toOverride?: string,
  ) {
    if (!caseId) return;
    void run(async () => {
      const bank = bankOverride ?? graphBankFilter;
      const minAmt = minAmtOverride ?? graphMinAmount;
      const fDate = fromOverride !== undefined ? fromOverride : from;
      const tDate = toOverride !== undefined ? toOverride : to;
      const params = new URLSearchParams({ depth });
      if (net) params.set("networkAccounts", net.accountIds.join(","));
      if (bank && bank !== "ALL") params.set("bankCode", bank);
      if (minAmt) params.set("minAmount", minAmt);
      const start = dateBoundary(fDate), end = dateBoundary(tDate, true);
      if (start) params.set("from", start);
      if (end) params.set("to", end);
      setGraph(await request<GraphData>(`/cases/${caseId}/graph?${params}`));
      setActiveNetworkId(net ? net.id : "ALL");
      setGraphViewMode("canvas");
      setAppliedFocus("");
      setFocus("");
      setGraphScopeLabel(net ? net.label : "");
      setSelectedNode(null);
      setSelectedEdgeGroup(null);
      setDetail(null);
    });
  }

  function filterGraph(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void run(async () => {
      const params = new URLSearchParams({ depth });
      const activeNet = networks.find((n) => n.id === activeNetworkId) ?? null;
      if (activeNet && !focus) params.set("networkAccounts", activeNet.accountIds.join(","));
      if (focus) params.set("focus", focus);
      if (graphBankFilter && graphBankFilter !== "ALL") params.set("bankCode", graphBankFilter);
      if (graphMinAmount) params.set("minAmount", graphMinAmount);
      const start = dateBoundary(from), end = dateBoundary(to, true);
      if (start) params.set("from", start);
      if (end) params.set("to", end);
      setGraph(await request<GraphData>(`/cases/${caseId}/graph?${params}`));
      setAppliedFocus(focus);
      const focusNode = accounts.find(({ data }) => data.id === focus)?.data;
      setGraphScopeLabel(
        focus || from || to || graphBankFilter !== "ALL" || graphMinAmount
          ? focusNode
            ? `Cụm của ${focusNode.label} (${depth} chặng)`
            : `Kết quả lọc${activeNet ? ` · ${activeNet.label}` : ""}`
          : activeNet
            ? activeNet.label
            : "",
      );
      setSelectedNode(null);
      setSelectedEdgeGroup(null);
      setDetail(null);
    });
  }

  function openAlert(alert: Alert) {
    void run(async () => {
      const notice = await request<Alert>(`/cases/${caseId}/alerts/${alert.id}`);
      const data = await request<GraphData>(`/cases/${caseId}/graph?alertId=${notice.id}`);
      setGraph(data);
      setGraphViewMode("canvas");
      setAppliedFocus("");
      setFocus("");
      setGraphScopeLabel(`5 GD cảnh báo · ${notice.accountLabel ?? notice.accountCode}`);
      setFrom("");
      setTo("");
      setSelectedNode(null);
      setSelectedEdgeGroup(null);
      setDetail(null);
      setActive(notice);
      setTab("graph");
    });
  }

  function openClusterOnGraph(cluster: AlertCluster) {
    void run(async () => {
      const params = new URLSearchParams({
        networkAccounts: cluster.memberIds.join(","),
      });
      const data = await request<GraphData>(`/cases/${caseId}/graph?${params}`);
      setGraph(data);
      setActiveNetworkId("ALL");
      setGraphViewMode("canvas");
      setFocus("");
      setAppliedFocus("");
      setGraphScopeLabel(`Cụm đường dây liên đới · ${cluster.hubName} (${cluster.memberCount} TK móc nối)`);
      setSelectedNode(null);
      setSelectedEdgeGroup(null);
      setDetail(null);
      setTab("graph");
    });
  }

  function showFullNetwork() {
    if (!caseId) return;
    const activeNet = networks.find((n) => n.id === activeNetworkId) ?? null;
    if (activeNet) {
      selectNetwork(activeNet);
      return;
    }
    void run(async () => {
      const data = await request<GraphData>(`/cases/${caseId}/graph`);
      setGraph(data);
      setAppliedFocus("");
      setFocus("");
      setGraphScopeLabel("");
      setSelectedNode(null);
      setSelectedEdgeGroup(null);
      setDetail(null);
    });
  }

  function drillIntoNode(node: GraphNode) {
    if (!caseId) return;
    void run(async () => {
      const params = new URLSearchParams({ focus: node.id, depth: "1" });
      const data = await request<GraphData>(`/cases/${caseId}/graph?${params}`);
      setGraph(data);
      setFocus(node.id);
      setAppliedFocus(node.id);
      setDepth("1");
      setGraphScopeLabel(`Cụm trực tiếp của ${node.label} (1 chặng)`);
      setSelectedNode(node);
      setSelectedEdgeGroup(null);
      setDetail(null);
    });
  }

  function openTransfer(edge: GraphEdge) {
    if (busy) return;
    void run(async () => setDetail(await request<Transfer>(`/cases/${caseId}/transfers/${edge.id}`)));
  }

  function openVoucherPdf(v: PaymentVoucher) {
    const previewUrl = apiUrl(`/cases/${caseId}/imports/${v.fileId}/preview.png`);
    const inlineUrl = apiUrl(`/cases/${caseId}/imports/${v.fileId}/source?inline=1`);
    const downloadUrl = apiUrl(`/cases/${caseId}/imports/${v.fileId}/source`);
    setPdfModal({ title: `${v.voucherNo} · ${v.debitBankCode} (${v.filename})`, previewUrl, url: inlineUrl, downloadUrl });
  }

  function openVoucherPdfByRef(ref: string | null) {
    if (!ref) return;
    const found = vouchers.find((v) => v.voucherNo === ref);
    if (found) openVoucherPdf(found);
  }

  function inspectVoucherByRef(ref: string | null) {
    if (!ref) return;
    const found = vouchers.find((v) => v.voucherNo === ref);
    if (found) {
      setSelectedVoucher(found);
      setTab("vouchers");
    }
  }

  function exportStrCsv(alert: Alert) {
    const refs = new Set(alert.evidence.map((e) => e.reference).filter(Boolean));
    const rows = vouchers.filter((v) => refs.has(v.voucherNo));
    const header = ["SoCT", "NgayGiaoDich", "NganHangNo", "SoTKNo", "TenNguoiTra", "NganHangCo", "SoTKCo", "TenNguoiHuong", "SoTien", "LoaiTien", "NoiDung"];
    const csvLines = [
      header.join(","),
      ...rows.map((r) =>
        [
          r.voucherNo,
          r.issueDate,
          r.debitBankCode,
          r.debitAccount,
          `"${(r.debitName ?? "").replace(/"/g, '""')}"`,
          r.creditBankCode,
          r.creditAccount,
          `"${(r.creditName ?? "").replace(/"/g, '""')}"`,
          r.amountMinor,
          r.currency,
          `"${(r.remarks ?? "").replace(/"/g, '""')}"`,
        ].join(",")
      ),
    ];
    const blob = new Blob(["\uFEFF" + csvLines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `bang-ke-STR-${alert.accountCode}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const nodeStats = useMemo(() => {
    if (!selectedNode) return null;
    let inAmt = 0n;
    let outAmt = 0n;
    let inCount = 0;
    let outCount = 0;
    for (const { data } of graph.elements.edges) {
      const amt = BigInt(data.amountMinor);
      if (data.target === selectedNode.id) {
        inAmt += amt;
        inCount += 1;
      }
      if (data.source === selectedNode.id) {
        outAmt += amt;
        outCount += 1;
      }
    }
    const relatedVouchers = selectedNode.accountCode
      ? vouchers.filter(
          (v) => v.debitAccount === selectedNode.accountCode || v.creditAccount === selectedNode.accountCode
        )
      : [];
    return { inAmt, outAmt, inCount, outCount, relatedVouchers };
  }, [selectedNode, graph.elements.edges, vouchers]);

  const [settingsOpen, setSettingsOpen] = useState(false);
  const [sampleMenuOpen, setSampleMenuOpen] = useState(false);

  const intakeStats = useMemo(() => {
    const bankMeta = [
      { code: "VTB", label: "VietinBank", color: "#0253c6" },
      { code: "VCB", label: "Vietcombank", color: "#006838" },
      { code: "BIDV", label: "BIDV", color: "#006b68" },
      { code: "AGRIBANK", label: "Agribank", color: "#9e1b32" },
    ];
    const counts = new Map<string, { count: number; total: number }>();
    for (const b of bankMeta) counts.set(b.code, { count: 0, total: 0 });
    for (const v of vouchers) {
      const code = v.debitBankCode || "VTB";
      const cur = counts.get(code) ?? { count: 0, total: 0 };
      cur.count += 1;
      cur.total += Number(v.amountMinor || 0);
      counts.set(code, cur);
    }
    const maxCount = Math.max(1, ...Array.from(counts.values()).map((x) => x.count));
    const banks = bankMeta.map((b) => {
      const stat = counts.get(b.code) ?? { count: 0, total: 0 };
      return {
        ...b,
        count: stat.count,
        totalVnd: stat.total,
        pct: Math.round((stat.count / maxCount) * 100),
      };
    });
    const highAlerts = alerts.filter((a) => a.severity === "HIGH").length;
    const medAlerts = alerts.length - highAlerts;
    const normalAccounts = Math.max(0, accounts.length - alerts.length);
    return { banks, highAlerts, medAlerts, normalAccounts, totalAccounts: Math.max(1, accounts.length) };
  }, [vouchers, alerts, accounts]);

  const [legalModal, setLegalModal] = useState<{
    ref: string;
    docs: { docCode: string; title: string; articleRef: string; content: string }[];
    loading: boolean;
  } | null>(null);

  async function openLegalModal(refText: string) {
    setLegalModal({ ref: refText, docs: [], loading: true });
    try {
      const docs = await request<{ docCode: string; title: string; articleRef: string; content: string }[]>(
        `/legal-docs?ref=${encodeURIComponent(refText)}`,
      );
      setLegalModal({ ref: refText, docs, loading: false });
    } catch (e) {
      setLegalModal({
        ref: refText,
        docs: [
          {
            docCode: "LUAT-PCRT-2022",
            title: "Lỗi tải điều luật từ cơ sở dữ liệu",
            articleRef: refText,
            content: e instanceof Error ? e.message : "Không thể tải nội dung điều luật.",
          },
        ],
        loading: false,
      });
    }
  }

  const chatFocusContext = useMemo<Record<string, string> | null>(() => {
    if (tab === "alerts") {
      const currentAlert = active ?? alerts[0];
      const ctx: Record<string, string> = { "Tab hiện tại": "4. Cảnh báo & STR" };
      if (currentAlert) {
        ctx["Cảnh báo đang xem"] = `${currentAlert.accountLabel ?? currentAlert.accountCode} (${currentAlert.matchedCount ?? 1}/${currentAlert.totalRules ?? 7} tiêu chí)`;
      }
      return ctx;
    }
    if (tab === "graph") {
      if (selectedNode) {
        return {
          "Tài khoản": selectedNode.label,
          "Số tài khoản": selectedNode.accountCode ?? "Chưa xác định",
          "Ngân hàng": selectedNode.bankCode ?? "Chưa xác định",
        };
      }
      if (selectedEdgeGroup) {
        const fromName = nodeById.get(selectedEdgeGroup.source)?.label ?? selectedEdgeGroup.source;
        const toName = nodeById.get(selectedEdgeGroup.target)?.label ?? selectedEdgeGroup.target;
        return {
          "Đối tượng": `${fromName} → ${toName}`,
          "Số giao dịch": `${selectedEdgeGroup.count} GD`,
          "Tổng tiền": amountLabel(selectedEdgeGroup.totalMinor.toString(), selectedEdgeGroup.currency),
        };
      }
      return { "Tab hiện tại": "3. Sơ đồ Dòng tiền" };
    }
    const tabLabels: Record<MoneyFlowView, string> = {
      intake: "1. Tiếp nhận & Nhập PDF",
      vouchers: "2. Kho Chứng từ PDF",
      graph: "3. Sơ đồ Dòng tiền",
      alerts: "4. Cảnh báo & STR",
      transfers: "5. Tra cứu Giao dịch",
    };
    return { "Tab hiện tại": tabLabels[tab] };
  }, [tab, active, alerts, selectedNode, selectedEdgeGroup, nodeById]);

  return (
    <EdmsShell
      activeView={tab}
      onSelectView={setTab}
      caseLabel={caseId ? caseName : undefined}
      onOpenSettings={() => setSettingsOpen(true)}
      counts={{
        vouchers: vouchers.length,
        nodes: graph.elements.nodes.length,
        alerts: alerts.length,
        transfers: graph.elements.edges.length,
      }}
    >
      <main>
        {busy && <p role="status" className="status-banner">Đang xử lý dữ liệu…</p>}
        {success && <p role="status" className="status-ok">{success}</p>}
        {error && <p className="error" role="alert">{error}</p>}

        {caseId && tab === "intake" && (
          <div className="kpi-grid" aria-label="Tổng quan hồ sơ">
            <div className="kpi-card">
              <span className="kpi-label">Tài khoản Big 4</span>
              <strong className="kpi-value">{accounts.length}</strong>
              <span className="kpi-sub">{graph.elements.nodes.length} nút trên sơ đồ</span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">Chứng từ PDF đã bóc</span>
              <strong className="kpi-value">{vouchers.length}</strong>
              <span className="kpi-sub">VTB · VCB · BIDV · Agribank</span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">Giao dịch đối soát</span>
              <strong className="kpi-value">{graph.elements.edges.length}</strong>
              <span className="kpi-sub">Click mũi tên xem PDF gốc</span>
            </div>
            <div className="kpi-card kpi-alert">
              <span className="kpi-label">Cảnh báo đáng ngờ</span>
              <strong className="kpi-value">{alerts.length}</strong>
              <span className="kpi-sub">
                {alerts[0] ? `${alerts[0].accountLabel ?? alerts[0].accountCode}` : "Không có cảnh báo"}
              </span>
            </div>
          </div>
        )}

        {tab === "intake" && (
          <>
            <section aria-label="Tiếp nhận hồ sơ và nhập chứng từ PDF" className="edms-card">
              <div className="card-head">
                <h3>Tải lên chứng từ Ủy nhiệm chi (PDF / Ảnh / JSON)</h3>
                <div className="sample-dropdown-wrap">
                  <button
                    type="button"
                    className="btn-secondary btn-sm"
                    onClick={() => setSampleMenuOpen((v) => !v)}
                  >
                    Tải file mẫu ▾
                  </button>
                  {sampleMenuOpen && (
                    <div className="sample-dropdown-menu" onMouseLeave={() => setSampleMenuOpen(false)}>
                      <a href={apiUrl("/demo-sample.pdf")} onClick={() => setSampleMenuOpen(false)}>
                        CHUNG_TU_DEMO.pdf (PDF ảnh VTB)
                      </a>
                      <a href={apiUrl("/demo-samples/vtb.png")} onClick={() => setSampleMenuOpen(false)}>
                        CHUNG_TU_DEMO_VTB.png (VietinBank)
                      </a>
                      <a href={apiUrl("/demo-samples/vcb.png")} onClick={() => setSampleMenuOpen(false)}>
                        CHUNG_TU_DEMO_VCB.png (Vietcombank)
                      </a>
                      <a href={apiUrl("/demo-samples/bidv.png")} onClick={() => setSampleMenuOpen(false)}>
                        CHUNG_TU_DEMO_BIDV.png (BIDV)
                      </a>
                      <a href={apiUrl("/demo-samples/agr.png")} onClick={() => setSampleMenuOpen(false)}>
                        CHUNG_TU_DEMO_AGR.png (Agribank)
                      </a>
                    </div>
                  )}
                </div>
              </div>
              <p className="muted-text">
                Hỗ trợ tự nhận diện mẫu <strong>VietinBank, Vietcombank, BIDV, Agribank</strong>: PDF chữ bóc qua <code>pypdf</code>, PDF ảnh scan và file ảnh (<code>.png</code>, <code>.jpg</code>...) tự động gọi <strong>OCR MCP</strong> (<code>doc_type=&quot;unc&quot;</code>).
              </p>
              <form onSubmit={previewImportFiles} className="inline-form">
                <label>
                  Chọn 1 hoặc nhiều file chứng từ (PDF, PNG/JPG, JSON)
                  <input
                    type="file"
                    name="files"
                    accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff,.bmp,.webp,.json,application/pdf,image/*,application/json"
                    multiple
                    required
                  />
                </label>
                <button className="btn btn-primary" disabled={busy}>Quét OCR chứng từ</button>
              </form>

              <div className="ocr-preview-slot">
                {pendingImports.length === 0 ? (
                  <div className="ocr-empty-placeholder">
                    <strong>Khung xem trước kết quả OCR chứng từ</strong>
                    <span>Chọn file chứng từ (PDF ảnh / PNG / JSON) và bấm &ldquo;Quét OCR chứng từ&rdquo; để xem trước dữ liệu bóc tách tại đây trước khi lưu PostgreSQL.</span>
                  </div>
                ) : (
                  <div className="preview-confirm-box" style={{ marginTop: 0 }}>
                    <div className="card-head">
                      <h3>Kết quả quét OCR trước khi lưu DB ({pendingImports.length} file)</h3>
                      <div className="action-row" style={{ marginTop: 0 }}>
                        <button type="button" className="btn-secondary" disabled={busy} onClick={() => setPendingImports([])}>
                          Hủy bỏ
                        </button>
                        <button type="button" className="btn btn-primary" disabled={busy} onClick={confirmSaveImports}>
                          Xác nhận lưu vào DB
                        </button>
                      </div>
                    </div>
                    {pendingImports.map((item, idx) => (
                      <div key={idx} className="preview-file-card">
                        <div className="preview-file-head">
                          <strong>{item.filename}</strong>
                          {item.duplicate ? (
                            <span className="badge-warn">Đã tồn tại trong hồ sơ</span>
                          ) : (
                            <span className="badge-ok">Sẵn sàng nạp mới</span>
                          )}
                        </div>
                        {item.vouchers.map((v, vIdx) => (
                          <div key={vIdx} className="preview-voucher-grid">
                            <div><small>Số CT / Mẫu NH</small><strong>{v.voucherNo} · {v.debitBankCode}</strong></div>
                            <div><small>Ngày lập</small><strong>{formatTime(v.issueDate)}</strong></div>
                            <div><small>Bên trả tiền (TK Nợ)</small><strong>{v.debitName} ({v.debitAccount})</strong></div>
                            <div><small>Bên thụ hưởng (TK Có)</small><strong>{v.creditName} ({v.creditAccount} · {v.creditBankCode})</strong></div>
                            <div><small>Số tiền</small><strong>{amountLabel(v.amountMinor, v.currency)}</strong></div>
                            <div><small>Bằng chữ</small><span>{v.amountInWords}</span></div>
                            <div style={{ gridColumn: "1 / -1" }}><small>Nội dung chuyển tiền</small><span>{v.remarks}</span></div>
                          </div>
                        ))}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </section>

            {caseId && (
              <section className="intake-charts-grid" aria-label="Biểu đồ thống kê hồ sơ">
                <div className="intake-chart-card">
                  <h3>Phân bổ Chứng từ &amp; Dòng tiền theo Big 4</h3>
                  <div className="bank-bars-list">
                    {intakeStats.banks.map((b) => (
                      <div key={b.code} className="bank-bar-row">
                        <div className="bank-bar-label">
                          <span>{b.label}</span>
                          <strong>{b.count} tờ · {(b.totalVnd / 1_000_000_000).toFixed(1)} tỷ</strong>
                        </div>
                        <div className="bank-bar-track">
                          <div
                            className="bank-bar-fill"
                            style={{ width: `${Math.max(4, b.pct)}%`, backgroundColor: b.color }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="intake-chart-card">
                  <h3>Phân loại Mức độ Rủi ro Tài khoản ({accounts.length} TK)</h3>
                  <div className="risk-stack-bar" aria-label="Tỷ lệ mức độ rủi ro">
                    <div
                      className="risk-seg risk-high"
                      style={{ width: `${(intakeStats.highAlerts / intakeStats.totalAccounts) * 100}%` }}
                      title={`Rủi ro cao: ${intakeStats.highAlerts}`}
                    />
                    <div
                      className="risk-seg risk-med"
                      style={{ width: `${(intakeStats.medAlerts / intakeStats.totalAccounts) * 100}%` }}
                      title={`Cần kiểm tra: ${intakeStats.medAlerts}`}
                    />
                    <div
                      className="risk-seg risk-ok"
                      style={{ width: `${(intakeStats.normalAccounts / intakeStats.totalAccounts) * 100}%` }}
                      title={`Bình thường: ${intakeStats.normalAccounts}`}
                    />
                  </div>
                  <div className="risk-legend-grid">
                    <div className="risk-legend-item">
                      <span className="dot" style={{ background: "#ff4d4f" }} />
                      <span>Rủi ro cao (HIGH)</span>
                      <strong>{intakeStats.highAlerts} TK</strong>
                    </div>
                    <div className="risk-legend-item">
                      <span className="dot" style={{ background: "#faad14" }} />
                      <span>Cần kiểm tra (MEDIUM)</span>
                      <strong>{intakeStats.medAlerts} TK</strong>
                    </div>
                    <div className="risk-legend-item">
                      <span className="dot" style={{ background: "#52c41a" }} />
                      <span>Bình thường</span>
                      <strong>{intakeStats.normalAccounts} TK</strong>
                    </div>
                  </div>
                </div>
              </section>
            )}
          </>
        )}

      {caseId && tab === "vouchers" && (
        <section aria-label="Kho Chứng từ Ủy nhiệm chi đã bóc tách">
          <div className="vouchers-toolbar">
            <h2>Kho Chứng từ PDF Big 4 ({filteredVouchers.length}/{vouchers.length})</h2>
            <div className="bank-pills">
              {BANK_FILTERS.map((b) => (
                <button
                  key={b.code}
                  type="button"
                  className={bankFilter === b.code ? "" : "btn-secondary"}
                  onClick={() => setBankFilter(b.code)}
                >
                  {b.label}
                </button>
              ))}
              <input
                type="search"
                placeholder="Tìm mã CT, tên TK, số TK..."
                value={voucherQuery}
                onChange={(e) => setVoucherQuery(e.target.value)}
              />
            </div>
          </div>

          {filteredVouchers.length === 0 ? (
            <p>Không tìm thấy chứng từ nào khớp bộ lọc.</p>
          ) : (
            <div className="vouchers-layout">
              <div className="vouchers-table-wrap vouchers-scroll">
                <table className="edms-table">
                  <thead>
                    <tr>
                      <th>Số CT</th>
                      <th>Thời gian</th>
                      <th>Bên trả tiền (TK Nợ)</th>
                      <th>Bên thụ hưởng (TK Có)</th>
                      <th>Số tiền</th>
                      <th>Chứng từ</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredVouchers.map((v) => (
                      <tr
                        key={v.id}
                        className={selectedVoucher?.id === v.id ? "is-selected" : ""}
                        onClick={() => setSelectedVoucher(v)}
                      >
                        <td><strong>{v.voucherNo}</strong></td>
                        <td>{formatTime(v.issueDate)}</td>
                        <td>
                          {v.debitName}
                          <br />
                          <small>{v.debitAccount} · {v.debitBankCode}</small>
                        </td>
                        <td>
                          {v.creditName}
                          <br />
                          <small>{v.creditAccount} · {v.creditBankCode}</small>
                        </td>
                        <td><strong>{amountLabel(v.amountMinor, v.currency)}</strong></td>
                        <td>
                          <button
                            type="button"
                            className="link"
                            onClick={(e) => {
                              e.stopPropagation();
                              openVoucherPdf(v);
                            }}
                          >
                            Xem PDF
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {selectedVoucher && (
                <div className="voucher-inspector">
                  <div className="inspector-head">
                    <h3>Đối chiếu 3 lớp · {selectedVoucher.voucherNo} ({selectedVoucher.filename})</h3>
                    <div className="mf-header-actions">
                      <a
                        href={apiUrl(`/cases/${caseId}/imports/${selectedVoucher.fileId}/source?inline=1`)}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="link"
                      >
                        Mở tab mới ↗
                      </a>
                      <a
                        href={apiUrl(`/cases/${caseId}/imports/${selectedVoucher.fileId}/source`)}
                        className="link"
                      >
                        Tải PDF
                      </a>
                    </div>
                  </div>
                  <p>
                    <strong>Nội dung:</strong> {selectedVoucher.remarks} · <strong>Số tiền bằng chữ:</strong>{" "}
                    {selectedVoucher.amountInWords}
                  </p>
                  <div className="voucher-three-pane">
                    <div>
                      <h4>1. Chứng từ PDF gốc</h4>
                      <div className="pdf-paper-box">
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img
                          className="pdf-preview-img"
                          src={apiUrl(`/cases/${caseId}/imports/${selectedVoucher.fileId}/preview.png`)}
                          alt={`Chứng từ ${selectedVoucher.voucherNo}`}
                        />
                      </div>
                    </div>
                    <div>
                      <h4>2. Raw Text bóc từ PDF (pypdf)</h4>
                      <pre className="code-box">{selectedVoucher.rawText}</pre>
                    </div>
                    <div>
                      <h4>3. Canonical JSON lưu DB (payment_vouchers)</h4>
                      <pre className="code-box">{JSON.stringify(selectedVoucher.extractedJson, null, 2)}</pre>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </section>
      )}

      {caseId && tab === "alerts" && (
        <section aria-label="Trung tâm cảnh báo và bảng kê STR">
          {!alertDetailOpen || !active ? (
            <>
              <div className="card-head" style={{ marginBottom: 12 }}>
                <div>
                  <h2 style={{ margin: 0 }}>
                    Danh sách Cảnh báo ({alerts.length} TK · {clusters.length} cụm đường dây)
                  </h2>
                  <p className="muted-text" style={{ margin: "2px 0 0" }}>
                    Chấm điểm theo 7 tiêu chí Luật PCRT 2022. Click một dòng để xem chi tiết checklist và bằng chứng chứng từ.
                  </p>
                </div>
                <button type="button" className="btn btn-primary" disabled={busy} onClick={() => setReEvalOpen(true)}>
                  Đánh giá lại
                </button>
              </div>

              <div className="vouchers-toolbar" style={{ marginBottom: 10 }}>
                <div className="bank-pills">
                  <button
                    type="button"
                    className={alertSubTab === "accounts" ? "" : "btn-secondary"}
                    onClick={() => { setAlertSubTab("accounts"); setAlertPage(1); }}
                  >
                    Tài khoản cảnh báo ({alerts.length})
                  </button>
                  <button
                    type="button"
                    className={alertSubTab === "clusters" ? "" : "btn-secondary"}
                    onClick={() => { setAlertSubTab("clusters"); setAlertPage(1); }}
                  >
                    Cụm đường dây liên đới ({clusters.length})
                  </button>
                </div>

                <div className="bank-pills">
                  {alertSubTab === "accounts" && (
                    <>
                      <button
                        type="button"
                        className={alertSevFilter === "all" ? "" : "btn-secondary"}
                        onClick={() => { setAlertSevFilter("all"); setAlertPage(1); }}
                      >
                        Tất cả
                      </button>
                      <button
                        type="button"
                        className={alertSevFilter === "HIGH" ? "" : "btn-secondary"}
                        onClick={() => { setAlertSevFilter("HIGH"); setAlertPage(1); }}
                      >
                        Rủi ro cao ({alerts.filter((a) => a.severity === "HIGH").length})
                      </button>
                      <button
                        type="button"
                        className={alertSevFilter === "MEDIUM" ? "" : "btn-secondary"}
                        onClick={() => { setAlertSevFilter("MEDIUM"); setAlertPage(1); }}
                      >
                        Cần kiểm tra ({alerts.filter((a) => a.severity !== "HIGH").length})
                      </button>
                    </>
                  )}
                  <input
                    type="search"
                    placeholder={alertSubTab === "accounts" ? "Tìm tên TK, số TK hoặc lý do..." : "Tìm đầu mối hoặc thành viên cụm..."}
                    value={alertQuery}
                    onChange={(e) => { setAlertQuery(e.target.value); setAlertPage(1); }}
                  />
                </div>
              </div>

              {alertSubTab === "accounts" ? (
                filteredAlerts.length === 0 ? (
                  <p className="muted-text">Không có tài khoản cảnh báo nào phù hợp.</p>
                ) : (
                  <>
                    <div className="vouchers-table-wrap">
                      <table className="edms-table">
                        <thead>
                          <tr>
                            <th>Tài khoản</th>
                            <th>Số TK</th>
                            <th>Lý do nổi bật</th>
                            <th>Tiêu chí</th>
                            <th>Điểm</th>
                            <th>Vào / Ra</th>
                            <th style={{ minWidth: 120, whiteSpace: "nowrap" }}>Mức độ</th>
                            <th style={{ minWidth: 96, whiteSpace: "nowrap" }}>Thao tác</th>
                          </tr>
                        </thead>
                        <tbody>
                          {pagedAlerts.map((alert) => (
                            <tr
                              key={alert.id}
                              style={{ cursor: "pointer" }}
                              onClick={() => { setActive(alert); setAlertDetailOpen(true); }}
                            >
                              <td><strong>{alert.accountLabel ?? alert.accountCode}</strong></td>
                              <td><code>{alert.accountCode}</code></td>
                              <td>{alert.reason}</td>
                              <td>{alert.matchedCount ?? 1}/{alert.totalRules ?? 7}</td>
                              <td><strong>{alert.riskScore ?? 0}/{alert.maxScore ?? 120}đ</strong></td>
                              <td>
                                {amountLabel(alert.incomingVnd, "VND")}
                                <br />
                                <small className="muted-text">Ra: {amountLabel(alert.outgoingVnd, "VND")}</small>
                              </td>
                              <td>
                                <span className={alert.severity === "HIGH" ? "badge-danger" : "badge-warn"}>
                                  {alert.severity === "HIGH" ? "Rủi ro cao" : "Cần kiểm tra"}
                                </span>
                              </td>
                              <td>
                                <button
                                  type="button"
                                  className="link"
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    setActive(alert);
                                    setAlertDetailOpen(true);
                                  }}
                                >
                                  Chi tiết →
                                </button>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>

                    {alertTotalPages > 1 && (
                      <div className="vouchers-toolbar" style={{ marginTop: 10 }}>
                        <small className="muted-text">
                          Trang {alertPage}/{alertTotalPages} · {filteredAlerts.length} tài khoản
                        </small>
                        <div className="bank-pills">
                          <button type="button" className="btn-secondary" disabled={alertPage <= 1} onClick={() => setAlertPage((p) => p - 1)}>
                            ← Trước
                          </button>
                          <button type="button" className="btn-secondary" disabled={alertPage >= alertTotalPages} onClick={() => setAlertPage((p) => p + 1)}>
                            Sau →
                          </button>
                        </div>
                      </div>
                    )}
                  </>
                )
              ) : filteredClusters.length === 0 ? (
                <p className="muted-text">Không có cụm đường dây liên đới nào phù hợp.</p>
              ) : (
                <>
                  <div className="vouchers-table-wrap">
                    <table className="edms-table">
                      <thead>
                        <tr>
                          <th>Cụm Đường dây</th>
                          <th>Đầu mối</th>
                          <th style={{ minWidth: 115, whiteSpace: "nowrap" }}>TK móc nối</th>
                          <th>Số GD</th>
                          <th>Tổng lưu chuyển</th>
                          <th>Thành viên tiêu biểu</th>
                          <th style={{ minWidth: 125, whiteSpace: "nowrap" }}>Thao tác</th>
                        </tr>
                      </thead>
                      <tbody>
                        {pagedClusters.map((c, idx) => (
                          <tr key={c.id} style={{ cursor: "pointer" }} onClick={() => openClusterOnGraph(c)}>
                            <td><strong>Cụm #{(alertPage - 1) * 10 + idx + 1}</strong></td>
                            <td><strong>{c.hubName}</strong></td>
                            <td><span className="badge-danger">{c.memberCount} TK</span></td>
                            <td>{c.transferCount} GD</td>
                            <td><strong>{amountLabel(c.totalVolumeVnd, "VND")}</strong></td>
                            <td>
                              {c.memberNames.slice(0, 4).join(", ")}
                              {c.memberNames.length > 4 ? ` (+${c.memberNames.length - 4} TK)` : ""}
                            </td>
                            <td>
                              <button
                                type="button"
                                className="link"
                                disabled={busy}
                                onClick={(e) => {
                                  e.stopPropagation();
                                  openClusterOnGraph(c);
                                }}
                              >
                                Xem biểu đồ →
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  {clusterTotalPages > 1 && (
                    <div className="vouchers-toolbar" style={{ marginTop: 10 }}>
                      <small className="muted-text">
                        Trang {alertPage}/{clusterTotalPages} · {filteredClusters.length} cụm
                      </small>
                      <div className="bank-pills">
                        <button type="button" className="btn-secondary" disabled={alertPage <= 1} onClick={() => setAlertPage((p) => p - 1)}>
                          ← Trước
                        </button>
                        <button type="button" className="btn-secondary" disabled={alertPage >= clusterTotalPages} onClick={() => setAlertPage((p) => p + 1)}>
                          Sau →
                        </button>
                      </div>
                    </div>
                  )}
                </>
              )}
            </>
          ) : (
            (() => {
              const current = active;
              return (
                <div className="alert-detail-col">
                  <div className="vouchers-toolbar" style={{ marginBottom: 12 }}>
                    <button type="button" className="btn-outline btn-sm" onClick={() => setAlertDetailOpen(false)}>
                      ← Quay lại danh sách cảnh báo
                    </button>
                    <div className="alert-actions-row">
                      <button type="button" disabled={busy} onClick={() => openAlert(current)}>
                        Kiểm tra {current.evidence.length} GD trên biểu đồ
                      </button>
                      <button type="button" className="btn-secondary" onClick={() => exportStrCsv(current)}>
                        Xuất bảng kê STR (CSV)
                      </button>
                    </div>
                  </div>

                  <div className="alert-detail-head">
                    <div>
                      <div className="alert-item-head">
                        <h3 style={{ margin: 0 }}>{current.accountLabel ?? current.accountCode}</h3>
                        <span className={current.severity === "HIGH" ? "badge-danger" : "badge-warn"}>
                          {current.severity === "HIGH" ? "Rủi ro cao" : "Cần kiểm tra"} · {current.riskScore ?? 0}/{current.maxScore ?? 120} điểm
                        </span>
                      </div>
                      <small style={{ color: "var(--text-muted)" }}>
                        Số TK: <code>{current.accountCode}</code> · Positive {current.matchedCount ?? 1}/{current.totalRules ?? 7} tiêu chí kiểm tra
                      </small>
                    </div>
                  </div>

                  {current.summary && <p className="alert-summary-box">{current.summary}</p>}

                  <h4>Checklist Đối chiếu Tiêu chí Gian lận &amp; Rửa tiền</h4>
                  <div className="checklist-grid">
                    {(current.checklist ?? []).map((item) => (
                      <div key={item.code} className={`checklist-row ${item.passed ? "is-positive" : "is-negative"}`}>
                        <div className="checklist-status">
                          <CriterionStatusTag state={item.passed ? "positive" : "negative"} />
                          <small className="checklist-weight">{item.passed ? `+${item.weight}đ` : "0đ"}</small>
                        </div>
                        <div className="checklist-body">
                          <div className="checklist-title">
                            <strong>{item.title}</strong>
                            <button
                              type="button"
                              className="checklist-law-btn"
                              onClick={() => void openLegalModal(item.legalRef)}
                              title="Xem nội dung điều luật"
                            >
                              <AntBookIcon size={12} />
                              <span>{item.legalRef}</span>
                            </button>
                          </div>
                          <p>{item.detail}</p>
                        </div>
                      </div>
                    ))}
                  </div>

                  <div className="alert-evidence-list" style={{ marginTop: 14 }}>
                    <small>Chứng từ bằng chứng ({current.evidence.length} tờ — bấm để xem PDF gốc):</small>
                    <div className="bank-pills" style={{ marginTop: 6 }}>
                      {current.evidence.map((ev) => (
                        <button
                          key={ev.id}
                          type="button"
                          className="btn-secondary"
                          onClick={() => openVoucherPdfByRef(ev.reference)}
                        >
                          📄 {ev.reference ?? ev.id}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              );
            })()
          )}
        </section>
      )}

      {caseId && tab === "transfers" && (
        <section aria-label="Tra cứu giao dịch">
          <div className="vouchers-toolbar">
            <h2>Tra cứu Giao dịch Đối soát ({filteredEdges.length}/{graph.elements.edges.length})</h2>
            <input
              type="search"
              placeholder="Tìm mã GD, bên chuyển, bên nhận..."
              value={txQuery}
              onChange={(e) => setTxQuery(e.target.value)}
            />
          </div>
          {filteredEdges.length === 0 ? (
            <p>Chưa có giao dịch khớp từ khóa.</p>
          ) : (
            <div className="vouchers-table-wrap vouchers-scroll">
              <table className="edms-table">
                <thead>
                  <tr>
                    <th>Mã GD</th>
                    <th>Thời gian</th>
                    <th>Bên chuyển</th>
                    <th>Bên nhận</th>
                    <th>Số tiền</th>
                    <th>Trạng thái</th>
                    <th>Chứng từ</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredEdges.map(({ data }) => (
                    <tr key={data.id}>
                      <td><strong>{data.reference ?? data.id}</strong></td>
                      <td>{formatTime(data.occurredAt)}</td>
                      <td>{nodeById.get(data.source)?.label ?? data.source}</td>
                      <td>{nodeById.get(data.target)?.label ?? data.target}</td>
                      <td><strong>{amountLabel(data.amountMinor, data.currency)}</strong></td>
                      <td>{statuses[data.reconciliationStatus]}</td>
                      <td>
                        <button type="button" className="link" onClick={() => openVoucherPdfByRef(data.reference)}>
                          Xem PDF
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {caseId && tab === "graph" && graphViewMode === "list" && (
        <section aria-labelledby="networks-list-heading">
          <div className="graph-section-head">
            <div>
              <h2 id="networks-list-heading">Danh sách Lưới Giao dịch ({filteredNetworks.length}/{networks.length})</h2>
              <p className="muted-text" style={{ margin: "2px 0 0" }}>
                Hệ thống tự động tách thành các lưới độc lập bằng thuật toán Union-Find. Click một lưới để mở sơ đồ dòng tiền chi tiết.
              </p>
            </div>
            <div className="graph-mode-btns">
              <button type="button" className="btn-outline" disabled={busy} onClick={() => setRebuildOpen(true)}>
                Tạo lại lưới giao dịch
              </button>
              <button type="button" className="btn-secondary" disabled={busy} onClick={() => selectNetwork(null)}>
                Xem toàn bộ mạng lưới
              </button>
            </div>
          </div>

          {networks.length > 0 && (
            <div className="intake-charts-grid" style={{ marginTop: 0, marginBottom: 14 }}>
              <div className="intake-chart-card">
                <h3>Thống kê Lưới theo Trạng thái &amp; Mẫu hình</h3>
                <div className="risk-stack-bar">
                  <div
                    className="risk-seg risk-high"
                    style={{ width: `${(networks.filter((n) => !n.isClean).length / Math.max(1, networks.length)) * 100}%` }}
                  />
                  <div
                    className="risk-seg risk-ok"
                    style={{ width: `${(networks.filter((n) => n.isClean).length / Math.max(1, networks.length)) * 100}%` }}
                  />
                </div>
                <div className="risk-legend-grid">
                  <div className="risk-legend-item">
                    <span className="dot" style={{ background: "#ff4d4f" }} />
                    <span>Lưới có dấu hiệu nghi ngờ</span>
                    <strong>{networks.filter((n) => !n.isClean).length} lưới</strong>
                  </div>
                  <div className="risk-legend-item">
                    <span className="dot" style={{ background: "#52c41a" }} />
                    <span>Lưới giao dịch sạch / bình thường</span>
                    <strong>{networks.filter((n) => n.isClean).length} lưới</strong>
                  </div>
                </div>
              </div>

              <div className="intake-chart-card">
                <h3>Top Lưới theo Quy mô Dòng tiền</h3>
                <div className="bank-bars-list">
                  {(() => {
                    const topNets = [...networks].sort((a, b) => Number(b.totalVolumeVnd) - Number(a.totalVolumeVnd)).slice(0, 5);
                    const maxVol = Math.max(1, ...topNets.map((x) => Number(x.totalVolumeVnd)));
                    return topNets.map((n) => (
                      <div key={n.id} className="bank-bar-row">
                        <div className="bank-bar-label">
                          <span>{n.label}</span>
                          <strong>{(Number(n.totalVolumeVnd) / 1_000_000_000).toFixed(1)} tỷ</strong>
                        </div>
                        <div className="bank-bar-track">
                          <div
                            className="bank-bar-fill"
                            style={{
                              width: `${Math.max(4, Math.round((Number(n.totalVolumeVnd) / maxVol) * 100))}%`,
                              backgroundColor: n.isClean ? "#52c41a" : "#0253c6",
                            }}
                          />
                        </div>
                      </div>
                    ));
                  })()}
                </div>
              </div>
            </div>
          )}

          <div className="vouchers-toolbar" style={{ marginBottom: 10 }}>
            <div className="bank-pills">
              <button type="button" className={netFilter === "all" ? "" : "btn-secondary"} onClick={() => { setNetFilter("all"); setNetPage(1); }}>
                Tất cả ({networks.length})
              </button>
              <button type="button" className={netFilter === "suspect" ? "" : "btn-secondary"} onClick={() => { setNetFilter("suspect"); setNetPage(1); }}>
                Có cảnh báo ({networks.filter((n) => !n.isClean).length})
              </button>
              <button type="button" className={netFilter === "clean" ? "" : "btn-secondary"} onClick={() => { setNetFilter("clean"); setNetPage(1); }}>
                Sạch ({networks.filter((n) => n.isClean).length})
              </button>
            </div>
            <input
              type="search"
              placeholder="Tìm tên lưới hoặc mẫu hình..."
              value={netQuery}
              onChange={(e) => { setNetQuery(e.target.value); setNetPage(1); }}
            />
          </div>

          <div className="vouchers-table-wrap">
            <table className="edms-table">
              <thead>
                <tr>
                  <th>Tên Lưới</th>
                  <th>Số nút</th>
                  <th>Số GD</th>
                  <th>Tổng dòng tiền</th>
                  <th>Cảnh báo</th>
                  <th>Trạng thái</th>
                  <th>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {pagedNetworks.map((net) => (
                  <tr key={net.id} onClick={() => selectNetwork(net)} style={{ cursor: "pointer" }}>
                    <td><strong>{net.label}</strong></td>
                    <td>{net.nodeCount}</td>
                    <td>{net.edgeCount}</td>
                    <td><strong>{amountLabel(net.totalVolumeVnd, "VND")}</strong></td>
                    <td>{net.alertCount} TK</td>
                    <td>
                      <span className={net.isClean ? "badge-ok" : "badge-danger"}>
                        {net.isClean ? "Sạch" : "Nghi ngờ"}
                      </span>
                    </td>
                    <td>
                      <button
                        type="button"
                        className="link"
                        onClick={(e) => {
                          e.stopPropagation();
                          selectNetwork(net);
                        }}
                      >
                        Mở sơ đồ →
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {netTotalPages > 1 && (
            <div className="action-row" style={{ justifyContent: "flex-end" }}>
              <button type="button" className="btn-secondary btn-sm" disabled={netPage <= 1} onClick={() => setNetPage((p) => p - 1)}>
                ← Trước
              </button>
              <span className="muted-text" style={{ margin: "6px 8px" }}>Trang {netPage}/{netTotalPages}</span>
              <button type="button" className="btn-secondary btn-sm" disabled={netPage >= netTotalPages} onClick={() => setNetPage((p) => p + 1)}>
                Sau →
              </button>
            </div>
          )}
        </section>
      )}

      {caseId && tab === "graph" && graphViewMode === "canvas" && (
        <section aria-labelledby="graph-heading">
          <div className="graph-section-head">
            <div className="mf-header-actions">
              <button type="button" className="btn-secondary btn-sm" onClick={() => setGraphViewMode("list")}>
                ← Danh sách Lưới ({networks.length})
              </button>
              <h2 id="graph-heading" style={{ margin: 0 }}>
                {graphScopeLabel || "Toàn bộ mạng lưới dòng tiền"}
              </h2>
            </div>
            <div className="graph-mode-btns">
              <button
                type="button"
                className="btn-outline"
                disabled={busy}
                onClick={() => setRebuildOpen(true)}
              >
                Tạo lại lưới giao dịch
              </button>
              {(activeNetworkId !== "ALL" || Boolean(graphScopeLabel)) && (
                <button
                  type="button"
                  className="btn-secondary"
                  disabled={busy}
                  onClick={() => selectNetwork(null)}
                >
                  Toàn bộ mạng lưới
                </button>
              )}
              {alerts[0] && (
                <button
                  type="button"
                  className={graphScopeLabel.startsWith("5 GD cảnh báo") ? "" : "btn-secondary"}
                  disabled={busy}
                  onClick={() => openAlert(alerts[0])}
                >
                  Chỉ xem 5 GD cảnh báo
                </button>
              )}
            </div>
          </div>

          {alerts[0] && (
            <div className="alert-strip">
              <span>
                <strong>Cảnh báo:</strong> {alerts[0].accountLabel ?? alerts[0].accountCode} ·{" "}
                {amountLabel(alerts[0].incomingVnd, "VND")} vào / {amountLabel(alerts[0].outgoingVnd, "VND")} ra
                {" "}({alerts[0].evidence.slice(0, 5).map((e) => e.reference ?? e.id).join(", ")}
                {alerts[0].evidence.length > 5 ? ` +${alerts[0].evidence.length - 5} CT khác` : ""})
              </span>
              <button type="button" className="link" disabled={busy} onClick={() => openAlert(alerts[0])}>
                Kiểm tra cụm cảnh báo →
              </button>
            </div>
          )}

          <form className="filters" onSubmit={filterGraph}>
            <label>
              Tài khoản
              <select value={focus} onChange={(e) => setFocus(e.target.value)}>
                <option value="">Tất cả tài khoản</option>
                {(() => {
                  const activeNet = networks.find((n) => n.id === activeNetworkId) ?? null;
                  const netSet = activeNet ? new Set(activeNet.accountIds) : null;
                  return accounts
                    .filter(({ data }) => !netSet || netSet.has(data.id))
                    .map(({ data }) => (
                      <option key={data.id} value={data.id}>
                        {data.label} · {data.accountCode} {data.bankCode ? `(${data.bankCode})` : ""}
                      </option>
                    ));
                })()}
              </select>
            </label>
            <label>
              Ngân hàng
              <select
                value={graphBankFilter}
                onChange={(e) => {
                  const val = e.target.value;
                  setGraphBankFilter(val);
                  const activeNet = networks.find((n) => n.id === activeNetworkId) ?? null;
                  selectNetwork(activeNet, val, undefined);
                }}
              >
                {BANK_FILTERS.map((b) => (
                  <option key={b.code} value={b.code}>{b.label}</option>
                ))}
              </select>
            </label>
            <label>
              Ngưỡng tiền
              <select
                value={graphMinAmount}
                onChange={(e) => {
                  const val = e.target.value;
                  setGraphMinAmount(val);
                  const activeNet = networks.find((n) => n.id === activeNetworkId) ?? null;
                  selectNetwork(activeNet, undefined, val);
                }}
              >
                <option value="">Tất cả giá trị</option>
                <option value="400000000">&gt;= 400 triệu (Điều 25)</option>
                <option value="1000000000">&gt;= 1 tỷ</option>
                <option value="10000000000">&gt;= 10 tỷ</option>
              </select>
            </label>
            <label>
              Từ ngày
              <input type="date" value={from} onChange={(e) => setFrom(e.target.value)} />
            </label>
            <label>
              Đến ngày
              <input type="date" value={to} onChange={(e) => setTo(e.target.value)} />
            </label>
            <label>
              Số chặng
              <input type="number" min={1} max={8} value={depth} onChange={(e) => setDepth(e.target.value)} />
            </label>
            <button disabled={busy}>Lọc</button>
          </form>

          {graphScopeLabel && (appliedFocus !== "" || activeNetworkId === "ALL") && (
            <div className="subgraph-bar">
              <span>
                Đang xem biểu đồ con: <strong>{graphScopeLabel}</strong> ({graph.elements.nodes.length} tài khoản ·{" "}
                {graph.elements.edges.length} GD)
              </span>
              <button type="button" disabled={busy} onClick={showFullNetwork}>
                {activeNetworkId !== "ALL" ? "← Quay lại lưới đang xem" : "← Quay lại toàn bộ mạng lưới"}
              </button>
            </div>
          )}

          {graph.meta.truncated && <p className="error">Kết quả đã đạt giới hạn. Hãy thu hẹp phạm vi.</p>}

          <div className={`workspace ${selectedNode || selectedEdgeGroup ? "has-inspector" : ""}`}>
            <div className="graph-col">
              {graph.elements.nodes.length > 0 ? (
                <MoneyGraph
                  graph={graph}
                  focus={appliedFocus}
                  evidence={evidenceIds}
                  alertAccountCodes={alertAccountCodes}
                  onSelectNode={(node) => {
                    setSelectedNode(node);
                    setSelectedEdgeGroup(null);
                    setDetail(null);
                  }}
                  onSelectEdgeGroup={(group) => {
                    setSelectedEdgeGroup(group);
                    setSelectedNode(null);
                    setDetail(null);
                  }}
                  onDrillNode={drillIntoNode}
                />
              ) : (
                <p>Chưa có giao dịch theo phạm vi đang xem.</p>
              )}

              <div className="legend-row">
                <span><i className="dot dot-vtb" />VietinBank</span>
                <span><i className="dot dot-vcb" />Vietcombank</span>
                <span><i className="dot dot-bidv" />BIDV</span>
                <span><i className="dot dot-agr" />Agribank</span>
                <span><i className="dot dot-ev" />Bằng chứng cảnh báo</span>
                <span>· Click Node hoặc Mũi tên để Zoom &amp; xem Chứng từ PDF</span>
              </div>
            </div>

          {(selectedNode || selectedEdgeGroup) && (
            <aside className="inspector-panel">
              {selectedNode && nodeStats ? (
                <div>
                  <div className="inspector-head">
                    <h2>Chi tiết Tài khoản</h2>
                    <button type="button" className="link" onClick={() => setSelectedNode(null)}>Đóng</button>
                  </div>
                  <p><strong>{selectedNode.label}</strong></p>
                  <p className="inspector-meta">
                    {selectedNode.bankCode ?? "Ngân hàng"} · <code>{selectedNode.accountCode ?? "Chưa xác định"}</code>
                  </p>
                  <div className="inspector-stats">
                    <div>
                      <small>Tổng tiền vào ({nodeStats.inCount} GD)</small>
                      <strong>{amountLabel(nodeStats.inAmt.toString(), "VND")}</strong>
                    </div>
                    <div>
                      <small>Tổng tiền ra ({nodeStats.outCount} GD)</small>
                      <strong>{amountLabel(nodeStats.outAmt.toString(), "VND")}</strong>
                    </div>
                  </div>
                  <div className="inspector-drill-row">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => drillIntoNode(selectedNode)}
                    >
                      Tách biểu đồ riêng TK này (1 chặng)
                    </button>
                    {graphScopeLabel && (appliedFocus !== "" || activeNetworkId === "ALL") && (
                      <button type="button" className="btn-secondary" disabled={busy} onClick={showFullNetwork}>
                        {activeNetworkId !== "ALL" ? "← Về lưới" : "← Toàn mạng"}
                      </button>
                    )}
                  </div>
                  <h3>Chứng từ PDF liên quan ({nodeStats.relatedVouchers.length})</h3>
                  <ul className="inspector-list">
                    {nodeStats.relatedVouchers.slice(0, 15).map((v) => (
                      <li key={v.id}>
                        <div><strong>{v.voucherNo}</strong> · {amountLabel(v.amountMinor, v.currency)}</div>
                        <small>{v.debitName} → {v.creditName}</small>
                        <div className="inspector-actions">
                          <button type="button" className="link" onClick={() => openVoucherPdf(v)}>Xem PDF</button>
                          <button type="button" className="link" onClick={() => inspectVoucherByRef(v.voucherNo)}>Kiểm tra Text/JSON</button>
                        </div>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : selectedEdgeGroup ? (
                <div>
                  <div className="inspector-head">
                    <h2>Chi tiết Luồng chuyển tiền</h2>
                    <button type="button" className="link" onClick={() => setSelectedEdgeGroup(null)}>Đóng</button>
                  </div>
                  <p>
                    <strong>{nodeById.get(selectedEdgeGroup.source)?.label ?? selectedEdgeGroup.source}</strong>
                    <br />→ <strong>{nodeById.get(selectedEdgeGroup.target)?.label ?? selectedEdgeGroup.target}</strong>
                  </p>
                  <p className="inspector-meta">
                    {selectedEdgeGroup.count} giao dịch · Tổng{" "}
                    <strong>{amountLabel(selectedEdgeGroup.totalMinor.toString(), selectedEdgeGroup.currency)}</strong>
                  </p>
                  <h3>Danh sách Ủy nhiệm chi ({selectedEdgeGroup.edges.length})</h3>
                  <ul className="inspector-list">
                    {selectedEdgeGroup.edges.map((e) => (
                      <li key={e.id}>
                        <div>
                          <strong>{e.reference ?? e.id}</strong> · {amountLabel(e.amountMinor, e.currency)}
                        </div>
                        <small>{formatTime(e.occurredAt)} · {statuses[e.reconciliationStatus]}</small>
                        <div className="inspector-actions">
                          <button type="button" className="link" onClick={() => openVoucherPdfByRef(e.reference)}>
                            Xem PDF
                          </button>
                          <button type="button" className="link" onClick={() => inspectVoucherByRef(e.reference)}>
                            Kiểm tra Text/JSON
                          </button>
                          <button type="button" className="link" onClick={() => openTransfer(e)}>
                            File gốc
                          </button>
                        </div>
                      </li>
                    ))}
                  </ul>
                  {detail && (
                    <div className="detail">
                      <h4>File nguồn · {detail.reference}</h4>
                      <ul>
                        {detail.sources.map((line) => (
                          <li key={line.sourceId}>
                            <a href={apiUrl(`/cases/${caseId}/imports/${line.importId}/source`)}>{line.filename}</a>
                            {" · "}{line.description}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              ) : null}
            </aside>
          )}
          </div>
        </section>
      )}

      {pdfModal && (
        <div className="pdf-modal-backdrop" role="dialog" aria-modal="true" onClick={() => setPdfModal(null)}>
          <div className="pdf-modal" onClick={(e) => e.stopPropagation()}>
            <div className="pdf-modal-head">
              <strong>{pdfModal.title}</strong>
              <div className="mf-header-actions">
                <a href={pdfModal.url} target="_blank" rel="noopener noreferrer" className="link">Mở PDF tab mới ↗</a>
                <a href={pdfModal.downloadUrl} className="link">Tải PDF</a>
                <button type="button" className="btn-secondary" onClick={() => setPdfModal(null)}>Đóng</button>
              </div>
            </div>
            <div className="pdf-modal-body">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img className="pdf-modal-img" src={pdfModal.previewUrl} alt={pdfModal.title} />
            </div>
          </div>
        </div>
      )}
      {rebuildOpen && caseId && (
        <RebuildNetworksModal
          caseId={caseId}
          initialFrom={from || "2026-01-01"}
          initialTo={to || "2026-12-31"}
          onClose={() => setRebuildOpen(false)}
          onCompleted={(nextNets, nextFrom, nextTo) => {
            setNetworks(nextNets);
            setFrom(nextFrom);
            setTo(nextTo);
            if (nextNets[0]) {
              selectNetwork(nextNets[0], undefined, undefined, nextFrom, nextTo);
            }
          }}
          onProceedToReEvaluate={() => setReEvalOpen(true)}
        />
      )}

      {reEvalOpen && caseId && (
        <ReEvaluateModal
          caseId={caseId}
          accounts={accounts}
          alertAccountCodes={alertAccountCodes}
          onClose={() => setReEvalOpen(false)}
          onCompleted={(nextAlerts, nextClusters) => {
            setAlerts(nextAlerts);
            setClusters(nextClusters);
            setActive(nextAlerts[0] ?? null);
          }}
        />
      )}

      {legalModal && (
        <div className="pdf-modal-backdrop" role="dialog" aria-modal="true" onClick={() => setLegalModal(null)}>
          <div className="legal-modal" onClick={(e) => e.stopPropagation()}>
            <div className="pdf-modal-head">
              <div>
                <strong>Căn cứ pháp lý · {legalModal.ref}</strong>
              </div>
              <button type="button" className="btn-secondary" onClick={() => setLegalModal(null)}>
                Đóng
              </button>
            </div>
            <div className="legal-modal-body">
              {legalModal.loading ? (
                <p className="muted-text">Đang tra cứu điều luật từ cơ sở dữ liệu...</p>
              ) : (
                legalModal.docs.map((doc, idx) => (
                  <article key={`${doc.docCode}-${idx}`} className="legal-doc-card">
                    <div className="legal-doc-meta">
                      <span className="ant-tag ant-tag-blue">{doc.docCode}</span>
                      <strong>{doc.title}</strong>
                    </div>
                    <div className="legal-doc-ref">{doc.articleRef}</div>
                    <p className="legal-doc-content">{doc.content}</p>
                  </article>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {settingsOpen && (
        <div className="pdf-modal-backdrop" role="dialog" aria-modal="true" onClick={() => setSettingsOpen(false)}>
          <div className="legal-modal" onClick={(e) => e.stopPropagation()}>
            <div className="pdf-modal-head">
              <strong>Cài đặt hệ thống &amp; Dữ liệu Demo</strong>
              <button type="button" className="btn-secondary" onClick={() => setSettingsOpen(false)}>
                Đóng
              </button>
            </div>
            <div className="legal-modal-body">
              <div className="legal-doc-card">
                <div className="legal-doc-ref">Dữ liệu Demo 132 Chứng từ Big 4</div>
                <p className="legal-doc-content">
                  Nạp lại bộ 132 Ủy nhiệm chi chuẩn Big 4 hoặc xóa toàn bộ chứng từ nhập thủ công để đưa hồ sơ về trạng thái gốc.
                </p>
                <div className="action-row" style={{ marginTop: 4 }}>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    disabled={busy}
                    onClick={() => {
                      setSettingsOpen(false);
                      void seedVouchersDemo();
                    }}
                  >
                    Nạp lại 132 tờ PDF mẫu Big 4
                  </button>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    disabled={busy || !caseId}
                    onClick={() => {
                      setSettingsOpen(false);
                      void resetDemoData();
                    }}
                  >
                    Xóa dữ liệu nhập thêm (Đặt lại demo)
                  </button>
                </div>
              </div>

              <div className="legal-doc-card">
                <div className="legal-doc-ref">Tạo hồ sơ trống mới</div>
                <form
                  onSubmit={(e) => {
                    setSettingsOpen(false);
                    void createCase(e);
                  }}
                  className="inline-form"
                  style={{ marginBottom: 0 }}
                >
                  <label style={{ flex: 1 }}>
                    Tên hồ sơ mới
                    <input value={caseName} onChange={(e) => setCaseName(e.target.value)} required maxLength={160} />
                  </label>
                  <button className="btn btn-outline" disabled={busy}>Tạo hồ sơ trống</button>
                </form>
              </div>
            </div>
          </div>
        </div>
      )}

      <ChatbotDrawer caseId={caseId} activeTab={tab} focusContext={chatFocusContext} />
      </main>
    </EdmsShell>
  );
}
