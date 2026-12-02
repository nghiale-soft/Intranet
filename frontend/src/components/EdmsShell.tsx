"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { BASE_PATH } from "../features/money-flow/api";

export type MoneyFlowView = "intake" | "vouchers" | "graph" | "alerts" | "transfers";

export type NavCounts = {
  vouchers: number;
  nodes: number;
  alerts: number;
  transfers: number;
};

function NavIcon({ id }: { id: MoneyFlowView }) {
  const props = { width: 17, height: 17, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 1.9, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  if (id === "intake") {
    return <svg {...props}><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="17 8 12 3 7 8" /><line x1="12" y1="3" x2="12" y2="15" /></svg>;
  }
  if (id === "vouchers") {
    return <svg {...props}><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" /><polyline points="14 2 14 8 20 8" /><line x1="16" y1="13" x2="8" y2="13" /><line x1="16" y1="17" x2="8" y2="17" /></svg>;
  }
  if (id === "graph") {
    return <svg {...props}><circle cx="18" cy="5" r="3" /><circle cx="6" cy="12" r="3" /><circle cx="18" cy="19" r="3" /><line x1="8.59" y1="13.51" x2="15.42" y2="17.49" /><line x1="15.41" y1="6.51" x2="8.59" y2="10.49" /></svg>;
  }
  if (id === "alerts") {
    return <svg {...props}><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" /><line x1="12" y1="9" x2="12" y2="13" /><line x1="12" y1="17" x2="12.01" y2="17" /></svg>;
  }
  return <svg {...props}><line x1="8" y1="6" x2="21" y2="6" /><line x1="8" y1="12" x2="21" y2="12" /><line x1="8" y1="18" x2="21" y2="18" /><line x1="3" y1="6" x2="3.01" y2="6" /><line x1="3" y1="12" x2="3.01" y2="12" /><line x1="3" y1="18" x2="3.01" y2="18" /></svg>;
}

const MENU_ITEMS: { id: MoneyFlowView; label: string; countKey?: keyof NavCounts }[] = [
  { id: "intake", label: "1. Tiếp nhận & Nhập PDF" },
  { id: "vouchers", label: "2. Kho Chứng từ PDF", countKey: "vouchers" },
  { id: "graph", label: "3. Sơ đồ Dòng tiền", countKey: "nodes" },
  { id: "alerts", label: "4. Cảnh báo & STR", countKey: "alerts" },
  { id: "transfers", label: "5. Tra cứu Giao dịch", countKey: "transfers" },
];

export function EdmsShell({
  activeView,
  onSelectView,
  counts,
  caseLabel,
  onOpenSettings,
  children,
}: {
  activeView: MoneyFlowView;
  onSelectView: (view: MoneyFlowView) => void;
  counts: NavCounts;
  caseLabel?: string;
  onOpenSettings?: () => void;
  children: ReactNode;
}) {
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!userMenuOpen) return;
    function onDocClick(e: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setUserMenuOpen(false);
      }
    }
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, [userMenuOpen]);

  return (
    <div className="edms-app">
      {/* Full-width white Header mirroring edms-web AppHeader */}
      <header className="edms-header">
        <div className="edms-header-brand" onClick={() => onSelectView("graph")} role="button" tabIndex={0}>
          <div className="edms-header-logo">
            <img src={`${BASE_PATH}/vtb-logo.png`} alt="VietinBank" />
          </div>
          <div className="edms-header-brand-text">
            <span className="edms-header-title">VietinBank QLTT</span>
            <span className="edms-header-sub">Phân tích Dòng tiền · Big 4</span>
          </div>
        </div>

        <div className="edms-header-right">
          {caseLabel && <span className="edms-case-chip" title={caseLabel}>{caseLabel}</span>}
          <button type="button" className="btn btn-primary btn-sm" onClick={() => onSelectView("intake")}>
            + Tải chứng từ PDF
          </button>
          <div className="edms-user-wrap" ref={menuRef}>
            <button
              type="button"
              className="edms-user-pill"
              aria-expanded={userMenuOpen}
              onClick={() => setUserMenuOpen((v) => !v)}
            >
              <span className="edms-avatar">QL</span>
              <span>Cán bộ QLTT</span>
              <span className="edms-caret">▾</span>
            </button>
            {userMenuOpen && (
              <div className="edms-user-dropdown" role="menu">
                <button
                  type="button"
                  role="menuitem"
                  className="edms-dropdown-item"
                  onClick={() => {
                    setUserMenuOpen(false);
                    onOpenSettings?.();
                  }}
                >
                  Cài đặt &amp; Dữ liệu Demo
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      <div className="edms-body">
        {/* Clean white Sidebar mirroring edms-web AppSidebar */}
        <aside className="edms-sidebar" aria-label="Điều hướng Phân tích Dòng tiền">
          <div className="edms-sidebar-group">PHÂN TÍCH DÒNG TIỀN</div>
          <nav className="edms-nav">
            {MENU_ITEMS.map((item) => {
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
                  <span className="edms-nav-left">
                    <NavIcon id={item.id} />
                    <span>{item.label}</span>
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
        </aside>

        <div className="edms-content">{children}</div>
      </div>
    </div>
  );
}
