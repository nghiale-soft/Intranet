"use client";

import type { ReactNode } from "react";

const navItems = [
  { id: "01", label: "01. Tiếp nhận & Hồ sơ", active: false, badge: "Phạm vi" },
  { id: "02", label: "02. Phân tích Dòng tiền", active: true, badge: "Demo" },
  { id: "03", label: "03. Tổng hợp & Báo cáo", active: false, badge: "Phạm vi" },
  { id: "04", label: "04. Tra cứu & Lưu trữ", active: false, badge: "Phạm vi" },
];

export function EdmsShell({ children }: { children: ReactNode }) {
  return (
    <div className="edms-layout">
      <aside className="edms-sidebar" aria-label="Điều hướng chính">
        <div className="edms-brand">
          <div className="edms-logo">VTB</div>
          <div>
            <div className="edms-brand-title">Intranet QLTT</div>
            <div className="edms-brand-sub">VietinBank · EDMS UI</div>
          </div>
        </div>

        <nav className="edms-nav">
          {navItems.map((item) => (
            <div
              key={item.id}
              className={`edms-nav-item ${item.active ? "is-active" : "is-disabled"}`}
              aria-current={item.active ? "page" : undefined}
            >
              <span className="edms-nav-label">{item.label}</span>
              <span className="edms-nav-badge">{item.badge}</span>
            </div>
          ))}
        </nav>

        <div className="edms-sidebar-footer">
          <div className="edms-env-pill">Môi trường Demo · Local</div>
        </div>
      </aside>

      <div className="edms-main-wrap">
        <header className="edms-topbar">
          <div className="edms-topbar-title">
            Phân tích Dòng tiền &amp; Xử lý Sao kê
          </div>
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
