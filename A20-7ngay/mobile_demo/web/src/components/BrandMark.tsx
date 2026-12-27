import { FlaskConical } from 'lucide-react';

interface BrandMarkProps {
  sourceLabel: string;
}

export function BrandMark({ sourceLabel }: BrandMarkProps) {
  return (
    <div className="brand-row">
      <div className="brand-identity">
        <svg
          width="26"
          height="26"
          viewBox="0 0 28 28"
          fill="none"
          aria-hidden="true"
          style={{ flexShrink: 0 }}
        >
          <rect width="28" height="28" rx="8" fill="#0B6B5E" />
          <path
            d="M7 19C9.5 19 10.5 10.5 14 10.5C17.5 10.5 18.5 16.5 21 16.5"
            stroke="#FFFFFF"
            strokeWidth="2.4"
            strokeLinecap="round"
          />
          <circle cx="7" cy="19" r="2.2" fill="#8FE5C8" />
          <circle cx="21" cy="16.5" r="2.2" fill="#FFD166" />
        </svg>
        <span className="brand-wordmark">Đỡ Kẹt TP.HCM</span>
      </div>
      <span className="source-pill" aria-label={`Nguồn dữ liệu: ${sourceLabel}`}>
        <FlaskConical size={13} aria-hidden="true" />
        <span>{sourceLabel}</span>
      </span>
    </div>
  );
}
