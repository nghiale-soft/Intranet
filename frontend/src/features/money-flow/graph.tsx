"use client";

import cytoscape, { type Core } from "cytoscape";
import { useEffect, useRef } from "react";
import { amountLabel, type GraphData, type GraphEdge } from "./api";

export function MoneyGraph({ graph, focus, evidence, onSelect }: {
  graph: GraphData;
  focus: string;
  evidence: string[];
  onSelect: (edge: GraphEdge) => void;
}) {
  const host = useRef<HTMLDivElement>(null);
  const ref = useRef<Core | null>(null);
  const select = useRef(onSelect);
  useEffect(() => { select.current = onSelect; }, [onSelect]);

  useEffect(() => {
    if (!host.current) return;
    const cy = cytoscape({
      container: host.current,
      elements: {
        nodes: graph.elements.nodes,
        edges: graph.elements.edges.map(({ data }) => ({
          data: { ...data, referenceLabel: data.reference ?? "Thiếu tham chiếu",
            amountLabel: amountLabel(data.amountMinor, data.currency) },
        })),
      },
      style: [
        { selector: "node", style: {
          "label": "data(label)", "font-size": 11, "background-color": "#176b80",
          "text-margin-y": -6, "text-wrap": "wrap", "text-max-width": "110px",
          "color": "#18333d", "width": 20, "height": 20,
        }},
        { selector: "node[coverage = 'counterparty_only']", style: { "background-color": "#7797a3" } },
        { selector: "node[coverage = 'unresolved']", style: { "background-color": "#c37821", "shape": "diamond" } },
        { selector: "edge", style: {
          "width": 1.5, "curve-style": "bezier", "line-color": "#809da7",
          "target-arrow-shape": "triangle", "target-arrow-color": "#809da7",
          "label": "data(referenceLabel)", "font-size": 9, "text-background-color": "#fff",
          "text-background-opacity": 0.95, "text-background-padding": "2px", "color": "#294e59",
        }},
        { selector: "edge[reconciliationStatus = 'needs_review']", style: { "line-style": "dashed" } },
        { selector: "edge.evidence", style: {
          "width": 4, "line-color": "#bd610c", "target-arrow-color": "#bd610c", "label": "data(amountLabel)",
        }},
      ],
      layout: { name: "breadthfirst", directed: false, roots: focus ? [focus] : undefined, padding: 30 },
      minZoom: 0.2,
      maxZoom: 3,
    });
    ref.current = cy;
    cy.on("tap", "edge", (event) => select.current(event.target.data() as GraphEdge));
    const observer = new ResizeObserver(() => cy.resize());
    observer.observe(host.current);
    return () => { observer.disconnect(); cy.destroy(); ref.current = null; };
  }, [graph, focus]);

  useEffect(() => {
    const cy = ref.current;
    if (!cy) return;
    cy.batch(() => {
      cy.edges().removeClass("evidence");
      for (const id of evidence) cy.getElementById(id).addClass("evidence");
    });
  }, [graph, focus, evidence]);

  return <div className="graph" ref={host} aria-label="Sơ đồ dòng tiền" />;
}
