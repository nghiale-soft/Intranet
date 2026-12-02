"use client";

import type { ReactNode } from "react";
import { BASE_PATH } from "../features/money-flow/api";

export type MoneyFlowView = "intake" | "vouchers" | "graph" | "alerts" | "transfers";

export type NavCounts = {
  vouchers: number;
  nodes: number;
  alerts: number;
  transfers: number;
};

const MENU_ITEMS: { id: MoneyFlowView; label: string; title: string; countKey?: keyof NavCounts }[] = [
  { id: "intake", label: "Tiếp nhận & Nhập chứng từ", title: "Tiếp nhận Hồ sơ & Nhập Chứng từ PDF / JSON / XML" },
  { id: "vouchers", label: "Kho Chứng từ PDF", title: "Kho Chứng từ Ủy nhiệm chi Big 4 & Đối chiếu 3 lớp", countKey: "vouchers" },
  { id: "graph", label: "Sơ đồ Dòng tiền", title: "Phân tích Mạng lưới Dòng tiền Big 4", countKey: "nodes" },
  { id: "alerts", label: "Cảnh báo & STR", title: "Trung tâm Cảnh báo Đáng ngờ & Bảng kê STR", countKey: "alerts" },
  { id: "transfers", label: "Tra cứu Giao dịch", title: "Tra cứu Bút toán & Đối soát Liên ngân hàng", countKey: "transfers" },
];

export function EdmsShell({
  activeView,
  onSelectView,
  counts,
  caseLabel,
  children,
}: {
  activeView: MoneyFlowView;
  onSelectView: (view: MoneyFlowView) => void;
  counts: NavCounts;
  caseLabel?: string;
  children: ReactNode;
}) {
  const current = MENU_ITEMS.find((m) => m.id === activeView) ?? MENU_ITEMS[2];

  return (
    <div className="edms-layout">
      <aside className="edms-sidebar" aria-label="Điều hướng Phân tích Dòng tiền">
        <div className="edms-brand">
          <div className="edms-logo-box">
            <img src={`${BASE_PATH}/vtb-logo.png`} alt="VietinBank" className="edms-logo-img" />
          </div>
          <div>
            <div className="edms-brand-title">Phân tích Dòng tiền</div>
            <div className="edms-brand-sub">VietinBank · Intranet QLTT</div>
          </div>
        </div>

        <div className="edms-nav-section-label">NGHIỆP VỤ MỤC 02</div>
        <nav className="edms-nav">
          {MENU_ITEMS.map((item, index) => {
            const isActive = item.id === activeView;
            const badgeVal = item.countKey ? counts[item.countKey] : undefined;
            return (
              <button
                key={item.id}
                type="button"
                className={`edms-nav-item ${isActive ? "is-active" : ""}`}
                aria-current={isActive ? "page" : undefined}
                onClick={() => onSelectView(item.id)}
              >
                <span className="edms-nav-label">
                  {index + 1}. {item.label}
                </span>
                {badgeVal !== undefined && (
                  <span className={`edms-nav-badge ${item.id === "alerts" && badgeVal > 0 ? "is-alert" : ""}`}>
                    {badgeVal}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="edms-sidebar-footer">
          {caseLabel && <div className="edms-case-pill" title={caseLabel}>{caseLabel}</div>}
          <div className="edms-env-pill">VietinBank QLTT · Demo Big 4</div>
        </div>
      </aside>

      <div className="edms-main-wrap">
        <header className="edms-topbar">
          <div className="edms-topbar-title">{current.title}</div>
          <div className="edms-topbar-actions">
            <span className="edms-status-dot" />
            <span className="edms-topbar-user">Cán bộ QLTT (Demo)</span>
          </div>
        </header>

        <div className="edms-content">{children}</div>
      </div>
    </div>
  );
}
