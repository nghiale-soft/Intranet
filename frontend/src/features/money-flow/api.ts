export type GraphNode = {
  id: string;
  label: string;
  accountCode?: string;
  bankCode?: string;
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

export type ChecklistItem = {
  code: string;
  title: string;
  legalRef: string;
  weight: number;
  passed: boolean;
  detail: string;
};

export type Alert = {
  id: string;
  reason: string;
  summary?: string;
  severity?: "HIGH" | "MEDIUM";
  riskScore?: number;
  maxScore?: number;
  matchedCount?: number;
  totalRules?: number;
  checklist?: ChecklistItem[];
  status: string;
  accountCode: string;
  accountLabel: string | null;
  incomingVnd: string;
  outgoingVnd: string;
  evidence: { id: string; reference: string | null }[];
};

export type AlertCluster = {
  id: string;
  hubAccountId: string;
  hubName: string;
  memberIds: string[];
  memberNames: string[];
  memberCount: number;
  transferCount: number;
  totalVolumeVnd: string;
};

export type NetworkCluster = {
  id: string;
  label: string;
  title: string;
  patternType: string;
  isClean: boolean;
  nodeCount: number;
  edgeCount: number;
  totalVolumeVnd: string;
  alertCount: number;
  accountIds: string[];
};

export type AccountEvaluation = {
  accountId: string;
  accountCode: string;
  accountLabel: string;
  bankCode: string | null;
  isAlert: boolean;
  severity: "HIGH" | "MEDIUM" | "LOW";
  riskScore: number;
  maxScore: number;
  matchedCount: number;
  totalRules: number;
  checklist: ChecklistItem[];
};

export type Transfer = Omit<GraphEdge, "source" | "target" | "sourceEntryCount"> & {
  sources: { filename: string; importId: string; sourceId: string; direction: string;
    description: string | null; timestamp: string }[];
};

export type PaymentVoucher = {
  id: string;
  fileId: string;
  filename: string;
  docType: string;
  voucherNo: string;
  issueDate: string;
  debitBankCode: string;
  debitBankName: string | null;
  debitAccount: string;
  debitName: string | null;
  debitAddress: string | null;
  creditBankCode: string;
  creditBankName: string | null;
  creditAccount: string;
  creditName: string | null;
  creditAddress: string | null;
  creditIdNumber: string | null;
  amountMinor: string;
  currency: string;
  amountInWords: string | null;
  feeType: string | null;
  feeAmount: string | null;
  remarks: string | null;
  rawText: string | null;
  extractedJson: Record<string, unknown> | null;
};

export const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

export function apiUrl(path: string): string {
  return `${BASE_PATH}/api/v1${path}`;
}

export async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(apiUrl(path), { ...options, cache: "no-store" });
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new Error(data?.error ?? `Không gọi được API (HTTP ${res.status}).`);
  if (data === null) throw new Error("API trả dữ liệu không hợp lệ.");
  return data as T;
}

const formatter = new Intl.NumberFormat("vi-VN");
export function amountLabel(value: string, currency: string) {
  return `${formatter.format(BigInt(value))} ${currency === "VND" ? "₫" : `${currency} (đơn vị nhỏ nhất)`}`;
}
