"use client";

import { useEffect, useRef, useState } from "react";
import { AntAlertIcon, AntNeutralIcon, AntSpinIcon } from "./AntIcons";
import { amountLabel, request, type NetworkCluster } from "./api";

function sleep(ms: number) {
  return new Promise<void>((resolve) => setTimeout(resolve, ms));
}

const PIPELINE_STEPS = [
  "Truy vấn Ủy nhiệm chi & giao dịch trong khoảng thời gian đã chọn",
  "Gộp cạnh giao dịch cùng chiều (Edge Aggregation)",
  "Chạy thuật toán Union-Find tách các thành phần liên thông",
  "Phân loại mẫu hình & xếp hạng rủi ro từng Lưới",
];

export function RebuildNetworksModal({
  caseId,
  initialFrom,
  initialTo,
  onClose,
  onCompleted,
  onProceedToReEvaluate,
}: {
  caseId: string;
  initialFrom: string;
  initialTo: string;
  onClose: () => void;
  onCompleted: (networks: NetworkCluster[], fromDate: string, toDate: string) => void;
  onProceedToReEvaluate: () => void;
}) {
  const [fromDate, setFromDate] = useState(initialFrom || "2026-01-01");
  const [toDate, setToDate] = useState(initialTo || "2026-12-31");
  const [phase, setPhase] = useState<"pick" | "scanning" | "done">("pick");
  const [stepIdx, setStepIdx] = useState(0);
  const [stats, setStats] = useState<{ transferCount: number; accountCount: number; voucherCount: number } | null>(null);
  const [builtNetworks, setBuiltNetworks] = useState<NetworkCluster[]>([]);
  const [visibleNets, setVisibleNets] = useState(0);
  const [error, setError] = useState("");
  const cancelledRef = useRef(false);

  useEffect(() => {
    cancelledRef.current = false;
    return () => {
      cancelledRef.current = true;
    };
  }, []);

  async function startRebuild() {
    if (fromDate && toDate && fromDate > toDate) {
      setError("Đến ngày phải sau Từ ngày.");
      return;
    }
    setError("");
    setPhase("scanning");
    setStepIdx(1);
    setBuiltNetworks([]);
    setVisibleNets(0);

    try {
      const payload: Record<string, string> = {};
      if (fromDate) payload.from = `${fromDate}T00:00:00+07:00`;
      if (toDate) payload.to = `${toDate}T23:59:59+07:00`;

      const resPromise = request<{
        networks: NetworkCluster[];
        transferCount: number;
        accountCount: number;
        voucherCount: number;
      }>(`/cases/${caseId}/networks/rebuild`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      await sleep(220);
      if (cancelledRef.current) return;
      setStepIdx(2);
      const res = await resPromise;
      if (cancelledRef.current) return;

      setStats({
        transferCount: res.transferCount,
        accountCount: res.accountCount,
        voucherCount: res.voucherCount,
      });
      await sleep(220);
      if (cancelledRef.current) return;
      setStepIdx(3);
      await sleep(240);
      if (cancelledRef.current) return;
      setStepIdx(4);
      setBuiltNetworks(res.networks);

      for (let i = 1; i <= res.networks.length; i++) {
        if (cancelledRef.current) return;
        setVisibleNets(i);
        await sleep(130);
      }

      if (!cancelledRef.current) {
        setPhase("done");
        onCompleted(res.networks, fromDate, toDate);
      }
    } catch (e) {
      if (!cancelledRef.current) {
        setError(e instanceof Error ? e.message : "Tạo lại lưới thất bại.");
        setPhase("pick");
      }
    }
  }

  const pct =
    phase === "done"
      ? 100
      : Math.min(95, Math.round(((stepIdx + (builtNetworks.length ? visibleNets / builtNetworks.length : 0)) / 5) * 100));

  return (
    <div className="pdf-modal-backdrop" role="dialog" aria-modal="true" onClick={phase === "scanning" ? undefined : onClose}>
      <div className="reeval-modal" onClick={(e) => e.stopPropagation()}>
        <div className="pdf-modal-head">
          <strong>Tạo lại Lưới Giao dịch (Thuật toán Union-Find)</strong>
          <button type="button" className="btn-secondary" disabled={phase === "scanning"} onClick={onClose}>
            Đóng
          </button>
        </div>

        <div className="reeval-body">
          {error && <p className="error">{error}</p>}

          {phase === "pick" && (
            <>
              <p className="muted-text" style={{ marginBottom: 4 }}>
                Chọn khoảng thời gian quét Ủy nhiệm chi. Các giao dịch ngoài khoảng thời gian này sẽ được cắt khỏi biên (node rìa chỉ có chiều đi hoặc đến).
              </p>
              <div className="reeval-scope-row">
                <label>
                  Quét từ ngày
                  <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)} />
                </label>
                <label>
                  Đến ngày
                  <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)} />
                </label>
              </div>
              <div className="reeval-footer">
                <button type="button" className="btn-secondary" onClick={onClose}>
                  Hủy
                </button>
                <button type="button" className="btn btn-primary" onClick={() => void startRebuild()}>
                  Bắt đầu quét &amp; tạo lưới
                </button>
              </div>
            </>
          )}

          {(phase === "scanning" || phase === "done") && (
            <div className="reeval-scan-wrap">
              <div className="reeval-progress-head">
                <strong>
                  {phase === "scanning"
                    ? `Đang quét Ủy nhiệm chi (${fromDate || "..."} → ${toDate || "..."})`
                    : `Hoàn tất: Tách được ${builtNetworks.length} lưới từ ${stats?.transferCount ?? 0} giao dịch`}
                </strong>
                <span>{pct}%</span>
              </div>
              <div className="reeval-progress-track">
                <div className="reeval-progress-fill" style={{ width: `${pct}%` }} />
              </div>

              <div className="reeval-live-card">
                <div className="reeval-steps-list">
                  {PIPELINE_STEPS.map((label, idx) => {
                    const done = stepIdx > idx + 1 || phase === "done";
                    const active = stepIdx === idx + 1 && phase === "scanning";
                    return (
                      <div
                        key={label}
                        className={`reeval-step-item ${done ? "is-neg" : active ? "is-pending" : "is-pending"}`}
                        style={done ? { background: "#f6ffed", borderColor: "#b7eb8f", color: "#389e0d" } : undefined}
                      >
                        <span className="reeval-step-icon">
                          {active ? <AntSpinIcon size={14} /> : done ? <AntAlertIcon size={14} /> : <AntNeutralIcon size={14} />}
                        </span>
                        <span className="reeval-step-title">{label}</span>
                        <span className={`ant-tag ${done ? "ant-tag-blue" : active ? "ant-tag-processing" : "ant-tag-default"}`}>
                          {done ? "Done" : active ? "Đang chạy" : "Chờ"}
                        </span>
                        <small className="reeval-step-score">
                          {idx === 0 && stats ? `${stats.transferCount} GD` : ""}
                        </small>
                      </div>
                    );
                  })}
                </div>
              </div>

              {builtNetworks.length > 0 && (
                <div className="reeval-results-log">
                  <h4>Danh sách Lưới đã tách ({visibleNets}/{builtNetworks.length})</h4>
                  <div className="reeval-log-scroll">
                    {builtNetworks.slice(0, visibleNets).map((net) => (
                      <div key={net.id} className="reeval-log-row">
                        <span>
                          <strong>{net.label}</strong>{" "}
                          <small>({net.nodeCount} nút · {net.edgeCount} GD · {amountLabel(net.totalVolumeVnd, "VND")})</small>
                        </span>
                        <span className={net.isClean ? "badge-ok" : "badge-danger"}>
                          {net.isClean ? "Sạch · 0 cảnh báo" : `${net.alertCount} TK cảnh báo`}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {phase === "done" && (
                <div className="reeval-footer">
                  <button type="button" className="btn-secondary" onClick={onClose}>
                    Xem sơ đồ ngay
                  </button>
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() => {
                      onClose();
                      onProceedToReEvaluate();
                    }}
                  >
                    Tiếp tục: Đánh giá lại Cảnh báo →
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
