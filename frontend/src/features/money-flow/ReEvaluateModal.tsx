"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { AntAlertIcon, AntNeutralIcon, AntSpinIcon, CriterionStatusTag } from "./AntIcons";
import { request, type AccountEvaluation, type Alert, type AlertCluster, type GraphNode } from "./api";

function sleep(ms: number) {
  return new Promise<void>((resolve) => setTimeout(resolve, ms));
}

export function ReEvaluateModal({
  caseId,
  accounts,
  alertAccountCodes,
  onClose,
  onCompleted,
}: {
  caseId: string;
  accounts: { data: GraphNode }[];
  alertAccountCodes: string[];
  onClose: () => void;
  onCompleted: (alerts: Alert[], clusters: AlertCluster[]) => void;
}) {
  const [scope, setScope] = useState<"all" | "selected">("all");
  const [query, setQuery] = useState("");
  const [selectedIds, setSelectedIds] = useState<string[]>(() =>
    accounts.filter((a) => a.data.accountCode && alertAccountCodes.includes(a.data.accountCode)).map((a) => a.data.id),
  );
  const [phase, setPhase] = useState<"pick" | "scanning" | "done">("pick");
  const [error, setError] = useState("");
  const [totalCount, setTotalCount] = useState(0);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [currentEval, setCurrentEval] = useState<AccountEvaluation | null>(null);
  const [visibleSteps, setVisibleSteps] = useState(0);
  const [finishedList, setFinishedList] = useState<AccountEvaluation[]>([]);
  const cancelledRef = useRef(false);

  useEffect(() => {
    cancelledRef.current = false;
    return () => {
      cancelledRef.current = true;
    };
  }, []);

  const filteredAccounts = useMemo(() => {
    const q = query.trim().toLowerCase();
    return accounts.filter(({ data }) => {
      if (!data.accountCode) return false;
      if (!q) return true;
      return data.label.toLowerCase().includes(q) || data.accountCode.toLowerCase().includes(q);
    });
  }, [accounts, query]);

  function toggleAccount(id: string) {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  }

  async function startScan() {
    if (scope === "selected" && selectedIds.length === 0) {
      setError("Vui lòng chọn ít nhất 1 tài khoản để đánh giá.");
      return;
    }
    setError("");
    setPhase("scanning");
    setFinishedList([]);
    setCurrentEval(null);
    setVisibleSteps(0);
    setCurrentIdx(0);

    try {
      const payload = scope === "all" ? {} : { accountIds: selectedIds };
      const res = await request<{
        evaluated: AccountEvaluation[];
        alerts: Alert[];
        clusters: AlertCluster[];
      }>(`/cases/${caseId}/alerts/re-evaluate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const list = res.evaluated;
      setTotalCount(list.length);
      const stepDelay = list.length > 8 ? 45 : 85;

      for (let i = 0; i < list.length; i++) {
        if (cancelledRef.current) return;
        const item = list[i];
        setCurrentIdx(i + 1);
        setCurrentEval(item);
        setVisibleSteps(0);
        for (let step = 1; step <= item.checklist.length; step++) {
          if (cancelledRef.current) return;
          setVisibleSteps(step);
          await sleep(stepDelay);
        }
        setFinishedList((prev) => [item, ...prev]);
        await sleep(list.length > 8 ? 70 : 140);
      }

      if (!cancelledRef.current) {
        setPhase("done");
        onCompleted(res.alerts, res.clusters);
      }
    } catch (e) {
      if (!cancelledRef.current) {
        setError(e instanceof Error ? e.message : "Đánh giá lại thất bại.");
        setPhase("pick");
      }
    }
  }

  const pct = totalCount > 0 ? Math.round((currentIdx / totalCount) * 100) : 0;
  const alertedInScan = finishedList.filter((x) => x.isAlert).length;

  return (
    <div className="pdf-modal-backdrop" role="dialog" aria-modal="true" onClick={phase === "scanning" ? undefined : onClose}>
      <div className="reeval-modal" onClick={(e) => e.stopPropagation()}>
        <div className="pdf-modal-head">
          <strong>Đánh giá lại Dấu hiệu Gian lận &amp; Liên đới (7 tiêu chí)</strong>
          <button type="button" className="btn-secondary" disabled={phase === "scanning"} onClick={onClose}>
            Đóng
          </button>
        </div>

        <div className="reeval-body">
          {error && <p className="error">{error}</p>}

          {phase === "pick" && (
            <>
              <div className="reeval-scope-row">
                <label className={`scope-card ${scope === "all" ? "is-active" : ""}`}>
                  <input
                    type="radio"
                    name="reevalScope"
                    checked={scope === "all"}
                    onChange={() => setScope("all")}
                  />
                  <div>
                    <strong>Tất cả tài khoản ({accounts.filter((a) => a.data.accountCode).length})</strong>
                    <small>Quét toàn bộ hệ thống và cập nhật cụm đường dây liên đới</small>
                  </div>
                </label>
                <label className={`scope-card ${scope === "selected" ? "is-active" : ""}`}>
                  <input
                    type="radio"
                    name="reevalScope"
                    checked={scope === "selected"}
                    onChange={() => setScope("selected")}
                  />
                  <div>
                    <strong>Chọn tài khoản cụ thể ({selectedIds.length} đã chọn)</strong>
                    <small>Đánh giá 1 hoặc nhiều tài khoản theo danh sách chỉ định</small>
                  </div>
                </label>
              </div>

              {scope === "selected" && (
                <div className="reeval-picker">
                  <div className="reeval-picker-bar">
                    <input
                      type="search"
                      placeholder="Tìm tên tài khoản hoặc số TK..."
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                    />
                    <button
                      type="button"
                      className="btn-secondary"
                      onClick={() =>
                        setSelectedIds(accounts.filter((a) => a.data.accountCode).map((a) => a.data.id))
                      }
                    >
                      Chọn tất cả
                    </button>
                    <button type="button" className="btn-secondary" onClick={() => setSelectedIds([])}>
                      Bỏ chọn
                    </button>
                  </div>
                  <div className="reeval-account-list">
                    {filteredAccounts.map(({ data }) => (
                      <label key={data.id} className="reeval-account-item">
                        <input
                          type="checkbox"
                          checked={selectedIds.includes(data.id)}
                          onChange={() => toggleAccount(data.id)}
                        />
                        <span>
                          <strong>{data.label}</strong>
                          <small>
                            {" "}· {data.accountCode} {data.bankCode ? `(${data.bankCode})` : ""}
                          </small>
                        </span>
                      </label>
                    ))}
                  </div>
                </div>
              )}

              <div className="reeval-footer">
                <button type="button" className="btn-secondary" onClick={onClose}>Hủy</button>
                <button type="button" className="btn btn-primary" onClick={() => void startScan()}>
                  Bắt đầu quét đánh giá
                </button>
              </div>
            </>
          )}

          {(phase === "scanning" || phase === "done") && (
            <div className="reeval-scan-wrap">
              <div className="reeval-progress-head">
                <strong>
                  {phase === "scanning"
                    ? `Đang quét: ${currentEval?.accountLabel ?? "..."} (${currentIdx}/${totalCount})`
                    : `Hoàn tất rà soát ${totalCount} tài khoản · Phát hiện ${alertedInScan} tài khoản có cảnh báo`}
                </strong>
                <span>{pct}%</span>
              </div>
              <div className="reeval-progress-track">
                <div className="reeval-progress-fill" style={{ width: `${pct}%` }} />
              </div>

              {currentEval && (
                <div className="reeval-live-card">
                  <div className="alert-item-head">
                    <strong>
                      {currentEval.accountLabel} ({currentEval.accountCode})
                    </strong>
                    <span className={currentEval.isAlert ? "badge-danger" : "badge-ok"}>
                      {visibleSteps >= currentEval.checklist.length
                        ? `${currentEval.matchedCount}/${currentEval.totalRules} tiêu chí · ${currentEval.riskScore}/${currentEval.maxScore}đ`
                        : "Đang rà checklist..."}
                    </span>
                  </div>
                  <div className="reeval-steps-list">
                    {currentEval.checklist.map((c, idx) => {
                      const revealed = idx < visibleSteps;
                      const state = !revealed ? "pending" : c.passed ? "positive" : "negative";
                      return (
                        <div
                          key={c.code}
                          className={`reeval-step-item ${!revealed ? "is-pending" : c.passed ? "is-pos" : "is-neg"}`}
                        >
                          <span className="reeval-step-icon">
                            {!revealed ? (
                              <AntSpinIcon size={14} />
                            ) : c.passed ? (
                              <AntAlertIcon size={14} />
                            ) : (
                              <AntNeutralIcon size={14} />
                            )}
                          </span>
                          <span className="reeval-step-title">{c.title}</span>
                          <CriterionStatusTag state={state} />
                          <small className="reeval-step-score">
                            {revealed ? (c.passed ? `+${c.weight}đ` : "0đ") : "..."}
                          </small>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              <div className="reeval-results-log">
                <h4>Kết quả đã quét ({finishedList.length}/{totalCount})</h4>
                <div className="reeval-log-scroll">
                  {finishedList.map((ev) => (
                    <div key={ev.accountId} className="reeval-log-row">
                      <span>
                        <strong>{ev.accountLabel}</strong> <small>({ev.accountCode})</small>
                      </span>
                      <span className={ev.isAlert ? "badge-danger" : "badge-ok"}>
                        {ev.isAlert ? `Cảnh báo · ${ev.matchedCount}/${ev.totalRules} (${ev.riskScore}đ)` : `Bình thường · ${ev.matchedCount}/${ev.totalRules}`}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {phase === "done" && (
                <div className="reeval-footer">
                  <button type="button" className="btn-secondary" onClick={() => setPhase("pick")}>
                    Quét lại nhóm khác
                  </button>
                  <button type="button" className="btn btn-primary" onClick={onClose}>
                    Xem kết quả trên trang Cảnh báo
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
