import type { CSSProperties } from "react";

export function AntAlertIcon({ size = 14 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
      <path d="M8 1a7 7 0 1 0 0 14A7 7 0 0 0 8 1zm-.6 3.5h1.2v4.6H7.4V4.5zm.6 7.3a.85.85 0 1 1 0-1.7.85.85 0 0 1 0 1.7z" />
    </svg>
  );
}

export function AntNeutralIcon({ size = 14 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" aria-hidden="true">
      <circle cx="8" cy="8" r="6.2" />
      <path d="M5.2 8h5.6" strokeLinecap="round" />
    </svg>
  );
}

export function AntSpinIcon({ size = 14 }: { size?: number }) {
  return (
    <svg className="ant-spin-svg" width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <circle cx="8" cy="8" r="6" stroke="currentColor" strokeOpacity="0.2" strokeWidth="1.8" />
      <path d="M14 8a6 6 0 0 0-6-6" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

export function AntBookIcon({ size = 13 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.4" aria-hidden="true">
      <path d="M2.5 3.2A1.7 1.7 0 0 1 4.2 1.5H13v12H4.2a1.7 1.7 0 0 0-1.7 1.5V3.2z" />
      <path d="M5.2 4.8h5.2M5.2 7.5h4.2" strokeLinecap="round" />
    </svg>
  );
}

export function CriterionStatusTag({
  state,
  style,
}: {
  state: "positive" | "negative" | "pending";
  style?: CSSProperties;
}) {
  if (state === "pending") {
    return (
      <span className="ant-tag ant-tag-processing" style={style}>
        <AntSpinIcon size={12} />
        <span>Đang quét</span>
      </span>
    );
  }
  if (state === "positive") {
    return (
      <span className="ant-tag ant-tag-red" style={style}>
        <AntAlertIcon size={12} />
        <span>Positive</span>
      </span>
    );
  }
  return (
    <span className="ant-tag ant-tag-default" style={style}>
      <AntNeutralIcon size={12} />
      <span>Negative</span>
    </span>
  );
}
