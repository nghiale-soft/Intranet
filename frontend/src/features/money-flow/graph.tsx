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
): LayoutOptions {
  if (mode === "concentric") {
    return {
      name: "concentric",
      animate: false,
      fit: true,
      padding: 64,
      avoidOverlap: true,
      equidistant: true,
      minNodeSpacing: 95,
      spacingFactor: 1.25,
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
      padding: 60,
      avoidOverlap: true,
      spacingFactor: 1.55,
      maximal: false,
    };
  }
  return {
    name: "cose",
    animate: false,
    fit: true,
    padding: 64,
    nodeRepulsion: () => 850_000,
    nodeOverlap: 65,
    idealEdgeLength: () => 230,
    edgeElasticity: () => 100,
    componentSpacing: 140,
    gravity: 0.12,
    numIter: 1200,
  };
}

export function MoneyGraph({
  graph,
  focus,
  evidence,
  alertAccountCodes,
  onSelectEdgeGroup,
  onSelectNode,
}: {
  graph: GraphData;
  focus: string;
  evidence: string[];
  alertAccountCodes: string[];
  onSelectEdgeGroup: (group: AggregatedEdge) => void;
  onSelectNode: (node: GraphNode) => void;
}) {
  const host = useRef<HTMLDivElement>(null);
  const wrapRef = useRef<HTMLDivElement>(null);
  const ref = useRef<Core | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [layoutMode, setLayoutMode] = useState<LayoutMode>("concentric");

  const onEdgeRef = useRef(onSelectEdgeGroup);
  const onNodeRef = useRef(onSelectNode);
  useEffect(() => { onEdgeRef.current = onSelectEdgeGroup; }, [onSelectEdgeGroup]);
  useEffect(() => { onNodeRef.current = onSelectNode; }, [onSelectNode]);

  useEffect(() => {
    if (!host.current) return;
    const evidenceSet = new Set(evidence);
    const alertCodeSet = new Set(alertAccountCodes);
    const evidenceNodeIds = new Set<string>();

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

    const aggEdges = Array.from(groupMap.values()).map((g) => {
      g.label = g.count > 1 ? `${g.count} GD · ${shortMoney(g.totalMinor)}` : shortMoney(g.totalMinor);
      const weight = Math.min(4.5, Math.max(1.4, Math.log10(Math.max(1, Number(g.totalMinor) / 1_000_000)) * 1.1));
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
      const size = Math.min(46, Math.max(26, 20 + Math.log10(Math.max(1, vol / 1_000_000)) * 4.5));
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
            "font-size": 10.5,
            "font-weight": 600,
            "background-color": "#0253c6",
            "text-valign": "bottom",
            "text-halign": "center",
            "text-margin-y": 6,
            "text-wrap": "wrap",
            "text-max-width": "125px",
            "text-background-color": "#ffffff",
            "text-background-opacity": 0.92,
            "text-background-padding": "3px",
            "text-background-shape": "roundrectangle",
            color: "#0f172a",
            width: "data(size)",
            height: "data(size)",
            "border-width": 2.5,
            "border-color": "#ffffff",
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
            "font-size": 11.5,
            "font-weight": 700,
            color: "#9a3412",
          },
        },
        {
          selector: "edge",
          style: {
            width: "data(weight)",
            "curve-style": "bezier",
            "control-point-step-size": 42,
            "line-color": "#94a3b8",
            opacity: 0.42,
            "target-arrow-shape": "triangle",
            "target-arrow-color": "#94a3b8",
            "arrow-scale": 1.1,
            "font-size": 9.5,
            "text-background-color": "#ffffff",
            "text-background-opacity": 0.94,
            "text-background-padding": "3px",
            "text-background-shape": "roundrectangle",
            "text-rotation": "autorotate",
            color: "#1e293b",
          },
        },
        {
          selector: "edge.evidence",
          style: {
            width: 3.8,
            opacity: 1,
            "line-color": "#d9530f",
            "target-arrow-color": "#d9530f",
            label: "data(label)",
            color: "#9a3412",
            "font-weight": 700,
            "z-index": 20,
          },
        },
        {
          selector: "edge.highlighted, edge:selected",
          style: {
            opacity: 1,
            width: 4,
            "line-color": "#0253c6",
            "target-arrow-color": "#0253c6",
            label: "data(label)",
            color: "#0b2e5e",
            "font-weight": 700,
            "z-index": 30,
          },
        },
        { selector: ".dimmed", style: { opacity: 0.14 } },
        { selector: "node.highlighted", style: { "border-width": 4, "border-color": "#0253c6", "z-index": 30 } },
      ],
      layout: buildLayout(layoutMode, alertCodeSet, evidenceNodeIds),
      minZoom: 0.25,
      maxZoom: 3.5,
      userZoomingEnabled: true,
      userPanningEnabled: true,
    });

    ref.current = cy;

    cy.on("tap", "node", (event) => {
      const node = event.target;
      const hood = node.closedNeighborhood();
      cy.batch(() => {
        cy.elements().removeClass("highlighted dimmed");
        cy.elements().not(hood).addClass("dimmed");
        hood.addClass("highlighted");
      });
      cy.stop();
      cy.animate({ fit: { eles: hood, padding: 80 } }, { duration: 240 });
      onNodeRef.current(node.data() as GraphNode);
    });

    cy.on("tap", "edge", (event) => {
      const edge = event.target;
      const pair = edge.connectedNodes().union(edge);
      cy.batch(() => {
        cy.elements().removeClass("highlighted dimmed");
        cy.elements().not(pair).addClass("dimmed");
        pair.addClass("highlighted");
      });
      cy.stop();
      cy.animate({ fit: { eles: pair, padding: 100 } }, { duration: 240 });
      onEdgeRef.current(edge.data() as AggregatedEdge);
    });

    cy.on("tap", (event) => {
      if (event.target === cy) {
        cy.elements().removeClass("highlighted dimmed");
      }
    });

    const observer = new ResizeObserver(() => cy.resize());
    observer.observe(host.current);
    return () => {
      observer.disconnect();
      cy.destroy();
      ref.current = null;
    };
  }, [graph, focus, evidence, alertAccountCodes, layoutMode]);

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
    cy.fit(undefined, 50);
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
      <div className="graph-controls" role="toolbar" aria-label="Điều khiển sơ đồ">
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
        <button type="button" className="btn-secondary" onClick={() => zoomBy(1.25)} title="Phóng to">+</button>
        <button type="button" className="btn-secondary" onClick={() => zoomBy(0.8)} title="Thu nhỏ">−</button>
        <button type="button" className="btn-secondary" onClick={fitAll} title="Vừa khung">Vừa khung</button>
        <button type="button" className="btn-secondary" onClick={toggleFullscreen} title="Toàn màn hình">
          {isFullscreen ? "Thu gọn" : "Toàn màn hình"}
        </button>
      </div>
      <div className="graph" ref={host} aria-label="Sơ đồ dòng tiền Big 4" />
    </div>
  );
}
