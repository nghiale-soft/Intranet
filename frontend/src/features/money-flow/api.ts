export type GraphNode = {
  id: string;
  label: string;
  accountCode?: string;
  coverage: "has_statement" | "counterparty_only" | "unresolved";
};

export type GraphEdge = {
  id: string;
  source: string;
  target: string;
  reference: string | null;
  amountMinor: string;
  currency: string;
  occurredAt: string;
  reconciliationStatus: "matched" | "one_sided" | "needs_review";
  sourceEntryCount: number;
};

export type GraphData = {
  elements: { nodes: { data: GraphNode }[]; edges: { data: GraphEdge }[] };
  meta: { truncated: boolean };
};

export type Alert = {
  id: string;
  reason: string;
  status: string;
  accountCode: string;
  accountLabel: string | null;
  incomingVnd: string;
  outgoingVnd: string;
  evidence: { id: string; reference: string | null }[];
};

export type Transfer = Omit<GraphEdge, "source" | "target" | "sourceEntryCount"> & {
  sources: { filename: string; importId: string; sourceId: string; direction: string;
    description: string | null; timestamp: string }[];
};

export async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`/api/v1${path}`, { ...options, cache: "no-store" });
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new Error(data?.error ?? `Không gọi được API (HTTP ${res.status}).`);
  if (data === null) throw new Error("API trả dữ liệu không hợp lệ.");
  return data as T;
}

const formatter = new Intl.NumberFormat("vi-VN");
export function amountLabel(value: string, currency: string) {
  return `${formatter.format(BigInt(value))} ${currency === "VND" ? "₫" : `${currency} (đơn vị nhỏ nhất)`}`;
}
