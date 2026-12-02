"use client";

import cytoscape, { type Core, type LayoutOptions } from "cytoscape";
import { useEffect, useRef, useState } from "react";
import { type GraphData, type GraphEdge, type GraphNode } from "./api";

export type AggregatedEdge = {
  id: string;
  source: string;
  target: string;
  count: number;
  totalMinor: bigint;
  currency: string;
  isEvidence: boolean;
  edges: GraphEdge[];
  label: string;
};

type LayoutMode = "concentric" | "breadthfirst" | "cose";

function shortMoney(value: bigint): string {
  const num = Number(value);
  if (num >= 1_000_000_000) return `${(num / 1_000_000_000).toFixed(2).replace(".", ",")} tỷ`;
  if (num >= 1_000_000) return `${(num / 1_000_000).toFixed(1).replace(".", ",")} tr`;
  return `${new Intl.NumberFormat("vi-VN").format(num)} ₫`;
}

function shortNodeName(label: string): string {
  return label
    .replace(/^Công ty TNHH\s+/i, "CTy ")
    .replace(/^Công ty Cổ phần\s+/i, "CTCP ");
}

function buildLayout(
  mode: LayoutMode,
  alertCodeSet: Set<string>,
  evidenceNodeIds: Set<string>,
  nodeCount: number,
): LayoutOptions {
  const isSmallSubgraph = nodeCount <= 10;
  if (mode === "concentric") {
    return {
      name: "concentric",
      animate: false,
      fit: true,
      padding: isSmallSubgraph ? 56 : 36,
      avoidOverlap: true,
      equidistant: isSmallSubgraph,
      minNodeSpacing: isSmallSubgraph ? 128 : 68,
      spacingFactor: isSmallSubgraph ? 1.35 : 0.92,
      startAngle: (3 / 2) * Math.PI,
      concentric: (node) => {
        const code = node.data("accountCode") as string | undefined;
        if (code && alertCodeSet.has(code)) return 30;
        if (evidenceNodeIds.has(node.id())) return 20;
        return Math.min(12, node.degree(false));
      },
      levelWidth: () => 8,
    };
  }
  if (mode === "breadthfirst") {
    return {
      name: "breadthfirst",
      directed: true,
      animate: false,
      fit: true,
      padding: isSmallSubgraph ? 56 : 36,
      avoidOverlap: true,
      spacingFactor: isSmallSubgraph ? 1.35 : 1.05,
      maximal: false,
      // Compact Left -> Right tiers so edges are short and labels never collide
      transform: (_node, pos) => ({ x: pos.y * 1.35, y: pos.x * 0.92 }),
    };
  }
  return {
    name: "cose",
    animate: false,
    fit: true,
    padding: isSmallSubgraph ? 56 : 36,
    nodeRepulsion: () => (isSmallSubgraph ? 900_000 : 450_000),
    nodeOverlap: isSmallSubgraph ? 80 : 48,
    idealEdgeLength: () => (isSmallSubgraph ? 210 : 145),
    edgeElasticity: () => 110,
    componentSpacing: 90,
    gravity: 0.24,
    numIter: 1000,
  };
}

export function MoneyGraph({
  graph,
  focus,
  evidence,
  alertAccountCodes,
  onSelectEdgeGroup,
  onSelectNode,
  onDrillNode,
}: {
  graph: GraphData;
  focus: string;
  evidence: string[];
  alertAccountCodes: string[];
  onSelectEdgeGroup: (group: AggregatedEdge) => void;
  onSelectNode: (node: GraphNode) => void;
  onDrillNode?: (node: GraphNode) => void;
}) {
  const host = useRef<HTMLDivElement>(null);
  const wrapRef = useRef<HTMLDivElement>(null);
  const ref = useRef<Core | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [layoutMode, setLayoutMode] = useState<LayoutMode>("concentric");
  const [hoverInfo, setHoverInfo] = useState<string>("");

  const onEdgeRef = useRef(onSelectEdgeGroup);
  const onNodeRef = useRef(onSelectNode);
  const onDrillRef = useRef(onDrillNode);
  useEffect(() => { onEdgeRef.current = onSelectEdgeGroup; }, [onSelectEdgeGroup]);
  useEffect(() => { onNodeRef.current = onSelectNode; }, [onSelectNode]);
  useEffect(() => { onDrillRef.current = onDrillNode; }, [onDrillNode]);

  const evidenceKey = evidence.join(",");
  const alertKey = alertAccountCodes.join(",");

  useEffect(() => {
    if (!host.current) return;
    const evidenceSet = new Set(evidence);
    const alertCodeSet = new Set(alertAccountCodes);
    const evidenceNodeIds = new Set<string>();
    const labelById = new Map<string, string>();
    for (const { data } of graph.elements.nodes) {
      labelById.set(data.id, shortNodeName(data.label));
    }

    // 1. Aggregate parallel edges (same source -> target)
    const groupMap = new Map<string, AggregatedEdge>();
    const nodeVolume = new Map<string, bigint>();

    for (const { data } of graph.elements.edges) {
      const amt = BigInt(data.amountMinor);
      nodeVolume.set(data.source, (nodeVolume.get(data.source) ?? 0n) + amt);
      nodeVolume.set(data.target, (nodeVolume.get(data.target) ?? 0n) + amt);

      const key = `${data.source}__${data.target}`;
      const existing = groupMap.get(key);
      const isEv = evidenceSet.has(data.id);
      if (isEv) {
        evidenceNodeIds.add(data.source);
        evidenceNodeIds.add(data.target);
      }
      if (existing) {
        existing.count += 1;
        existing.totalMinor += amt;
        existing.isEvidence = existing.isEvidence || isEv;
        existing.edges.push(data);
      } else {
        groupMap.set(key, {
          id: key,
          source: data.source,
          target: data.target,
          count: 1,
          totalMinor: amt,
          currency: data.currency,
          isEvidence: isEv,
          edges: [data],
          label: "",
        });
      }
    }

    // Place non-evidence edges first, evidence edges last so hit-testing always prefers evidence edges
    const aggEdges = Array.from(groupMap.values())
      .sort((a, b) => Number(a.isEvidence) - Number(b.isEvidence))
      .map((g) => {
        g.label = g.count > 1 ? `${g.count} GD · ${shortMoney(g.totalMinor)}` : shortMoney(g.totalMinor);
        const weight = Math.min(4.2, Math.max(1.5, Math.log10(Math.max(1, Number(g.totalMinor) / 1_000_000)) * 1.05));
        return {
          data: {
            ...g,
            totalMinorStr: g.totalMinor.toString(),
            weight,
          },
          classes: g.isEvidence ? "evidence" : "",
        };
      });

    const cyNodes = graph.elements.nodes.map(({ data }) => {
      const vol = Number(nodeVolume.get(data.id) ?? 0n);
      const size = Math.min(44, Math.max(26, 20 + Math.log10(Math.max(1, vol / 1_000_000)) * 4.2));
      const isAlertHub = Boolean(data.accountCode && alertCodeSet.has(data.accountCode));
      const bankTag = data.bankCode && data.bankCode !== "UNRESOLVED" ? `\n[${data.bankCode}]` : "";
      return {
        data: {
          ...data,
          displayLabel: `${shortNodeName(data.label)}${bankTag}`,
          size,
        },
        classes: isAlertHub ? "alert-hub" : "",
      };
    });

    const cy = cytoscape({
      container: host.current,
      elements: { nodes: cyNodes, edges: aggEdges },
      style: [
        {
          selector: "node",
          style: {
            label: "data(displayLabel)",
            "font-size": 11,
            "font-weight": 600,
            "background-color": "#0253c6",
            "text-valign": "bottom",
            "text-halign": "center",
            "text-margin-y": 6,
            "text-wrap": "wrap",
            "text-max-width": "130px",
            "text-background-color": "#ffffff",
            "text-background-opacity": 0.94,
            "text-background-padding": "3px",
            "text-background-shape": "roundrectangle",
            color: "#0f172a",
            width: "data(size)",
            height: "data(size)",
            "border-width": 2.5,
            "border-color": "#ffffff",
            "z-index": 40,
            "z-index-compare": "manual",
          },
        },
        { selector: "node[bankCode = 'VTB']", style: { "background-color": "#0253c6" } },
        { selector: "node[bankCode = 'VCB']", style: { "background-color": "#006838" } },
        { selector: "node[bankCode = 'BIDV']", style: { "background-color": "#006b68" } },
        { selector: "node[bankCode = 'AGRIBANK']", style: { "background-color": "#9e1b32" } },
        { selector: "node[coverage = 'unresolved']", style: { "background-color": "#c37821", shape: "diamond" } },
        {
          selector: "node.alert-hub",
          style: {
            "border-width": 5,
            "border-color": "#d9530f",
            "font-size": 12,
            "font-weight": 700,
            color: "#9a3412",
            "z-index": 50,
          },
        },
        {
          selector: "edge",
          style: {
            width: "data(weight)",
            "curve-style": "bezier",
            "control-point-step-size": 34,
            "line-color": "#94a3b8",
            opacity: 0.25,
            "target-arrow-shape": "triangle",
            "target-arrow-color": "#94a3b8",
            "arrow-scale": 1.0,
            "font-size": 10,
            "text-background-color": "#ffffff",
            "text-background-opacity": 0.96,
            "text-background-padding": "3px",
            "text-background-shape": "roundrectangle",
            color: "#1e293b",
            "z-index": 5,
            "z-index-compare": "manual",
          },
        },
        {
          selector: "edge.evidence",
          style: {
            width: 3.5,
            opacity: 0.92,
            "line-color": "#d9530f",
            "target-arrow-color": "#d9530f",
            label: "data(label)",
            color: "#9a3412",
            "font-weight": 700,
            "z-index": 20,
          },
        },
        {
          selector: "edge.hovered, edge.highlighted, edge:selected",
          style: {
            opacity: 1,
            width: 4.5,
            "line-color": "#0253c6",
            "target-arrow-color": "#0253c6",
            label: "data(label)",
            color: "#0b2e5e",
            "font-weight": 700,
            "z-index": 120,
          },
        },
        { selector: ".dimmed", style: { opacity: 0.14 } },
        { selector: "node.hovered, node.highlighted", style: { "border-width": 4.5, "border-color": "#0253c6", "z-index": 120 } },
      ],
      layout: buildLayout(layoutMode, alertCodeSet, evidenceNodeIds, cyNodes.length),
      minZoom: 0.25,
      maxZoom: 3.5,
      userZoomingEnabled: true,
      userPanningEnabled: true,
    });

    ref.current = cy;

    cy.on("mouseover", "node", (event) => {
      const node = event.target;
      node.addClass("hovered");
      if (host.current) host.current.style.cursor = "pointer";
      const d = node.data() as GraphNode;
      setHoverInfo(`Tài khoản: ${d.label}${d.bankCode ? ` (${d.bankCode})` : ""} — Click xem chi tiết · Double-click tách cụm nhỏ`);
    });

    cy.on("mouseout", "node", (event) => {
      event.target.removeClass("hovered");
      if (host.current) host.current.style.cursor = "grab";
      setHoverInfo("");
    });

    cy.on("mouseover", "edge", (event) => {
      const edge = event.target;
      edge.addClass("hovered");
      if (host.current) host.current.style.cursor = "pointer";
      const d = edge.data() as AggregatedEdge;
      const from = labelById.get(d.source) ?? d.source;
      const to = labelById.get(d.target) ?? d.target;
      setHoverInfo(`Luồng tiền: ${from} → ${to} · ${d.label} — Click để xem Ủy nhiệm chi`);
    });

    cy.on("mouseout", "edge", (event) => {
      event.target.removeClass("hovered");
      if (host.current) host.current.style.cursor = "grab";
      setHoverInfo("");
    });

    let tapTimer: ReturnType<typeof setTimeout> | null = null;
    let lastTappedId = "";
    let lastTapAt = 0;

    cy.on("tap", "node", (event) => {
      const node = event.target;
      const nodeData = node.data() as GraphNode;
      const now = Date.now();

      if (lastTappedId === nodeData.id && now - lastTapAt < 320) {
        if (tapTimer) {
          clearTimeout(tapTimer);
          tapTimer = null;
        }
        lastTappedId = "";
        lastTapAt = 0;
        onDrillRef.current?.(nodeData);
        return;
      }

      lastTappedId = nodeData.id;
      lastTapAt = now;
      if (tapTimer) clearTimeout(tapTimer);
      tapTimer = setTimeout(() => {
        tapTimer = null;
        const hood = node.closedNeighborhood();
        cy.batch(() => {
          cy.elements().removeClass("highlighted dimmed");
          cy.elements().not(hood).addClass("dimmed");
          hood.addClass("highlighted");
        });
        onNodeRef.current(nodeData);
        ensureGraphInView();
        setTimeout(() => {
          cy.resize();
          cy.stop();
          cy.animate({ fit: { eles: hood, padding: 64 } }, { duration: 220 });
        }, 60);
      }, 240);
    });

    cy.on("tap", "edge", (event) => {
      const edge = event.target;
      const pair = edge.connectedNodes().union(edge);
      cy.batch(() => {
        cy.elements().removeClass("highlighted dimmed");
        cy.elements().not(pair).addClass("dimmed");
        pair.addClass("highlighted");
      });
      ensureGraphInView();
      cy.stop();
      cy.animate({ fit: { eles: pair, padding: 90 } }, { duration: 240 });
      onEdgeRef.current(edge.data() as AggregatedEdge);
    });

    cy.on("tap", (event) => {
      if (event.target === cy) {
        cy.elements().removeClass("highlighted dimmed");
      }
    });

    const observer = new ResizeObserver(() => {
      cy.resize();
    });
    observer.observe(host.current);
    return () => {
      if (tapTimer) clearTimeout(tapTimer);
      observer.disconnect();
      cy.destroy();
      ref.current = null;
    };
  }, [graph, focus, evidenceKey, alertKey, layoutMode]);

  function ensureGraphInView() {
    const el = wrapRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    if (rect.top < 68 || rect.bottom > window.innerHeight - 12) {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }

  function zoomBy(factor: number) {
    const cy = ref.current;
    if (!cy) return;
    const next = Math.min(3.5, Math.max(0.25, cy.zoom() * factor));
    cy.zoom({ level: next, renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 } });
  }

  function fitAll() {
    const cy = ref.current;
    if (!cy) return;
    cy.elements().removeClass("highlighted dimmed");
    ensureGraphInView();
    setTimeout(() => {
      cy.resize();
      cy.stop();
      cy.fit(undefined, 54);
    }, 60);
  }

  function toggleFullscreen() {
    if (!wrapRef.current) return;
    if (!document.fullscreenElement) {
      void wrapRef.current.requestFullscreen().then(() => setIsFullscreen(true)).catch(() => {});
    } else {
      void document.exitFullscreen().then(() => setIsFullscreen(false)).catch(() => {});
    }
  }

  return (
    <div className={`graph-wrap ${isFullscreen ? "is-fullscreen" : ""}`} ref={wrapRef}>
      <div className="graph-toolbar" role="toolbar" aria-label="Điều khiển sơ đồ">
        <div className="graph-layout-group" role="group" aria-label="Kiểu bố cục">
          <button
            type="button"
            className={layoutMode === "concentric" ? "is-active" : "btn-secondary"}
            onClick={() => setLayoutMode("concentric")}
          >
            Đồng tâm
          </button>
          <button
            type="button"
            className={layoutMode === "breadthfirst" ? "is-active" : "btn-secondary"}
            onClick={() => setLayoutMode("breadthfirst")}
          >
            Phân tầng
          </button>
          <button
            type="button"
            className={layoutMode === "cose" ? "is-active" : "btn-secondary"}
            onClick={() => setLayoutMode("cose")}
          >
            Mạng lưới
          </button>
        </div>
        <div className="graph-zoom-group">
          <button type="button" className="btn-secondary" onClick={() => zoomBy(1.25)} title="Phóng to">+</button>
          <button type="button" className="btn-secondary" onClick={() => zoomBy(0.8)} title="Thu nhỏ">−</button>
          <button type="button" className="btn-secondary" onClick={fitAll} title="Vừa khung">Vừa khung</button>
          <button type="button" className="btn-secondary" onClick={toggleFullscreen} title="Toàn màn hình">
            {isFullscreen ? "Thu gọn" : "Toàn màn hình"}
          </button>
        </div>
      </div>
      <div className="graph-stage">
        <div className="graph" ref={host} aria-label="Sơ đồ dòng tiền Big 4" />
        {hoverInfo && <div className="graph-hover-tip">{hoverInfo}</div>}
      </div>
    </div>
  );
}
