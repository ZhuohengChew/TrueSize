import type { SVGProps } from "react";

type P = SVGProps<SVGSVGElement> & { size?: number };

const base = (size = 20, props: P) => ({
  width: size, height: size, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor",
  strokeWidth: 1.8, strokeLinecap: "round" as const, strokeLinejoin: "round" as const,
  "aria-hidden": true, ...props,
});

export const SearchIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></svg>
);
export const CartIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M3 4h2.5l2.2 11h10.6L20.5 7H6.6" /><circle cx="9" cy="19.5" r="1.3" /><circle cx="17" cy="19.5" r="1.3" /></svg>
);
export const CubeIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M12 2.8 20 7.2v9.6l-8 4.4-8-4.4V7.2z" /><path d="M4 7.2l8 4.4 8-4.4M12 11.6v9.6" /></svg>
);
export const ArIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}>
    <path d="M3 8V5a2 2 0 0 1 2-2h3M16 3h3a2 2 0 0 1 2 2v3M21 16v3a2 2 0 0 1-2 2h-3M8 21H5a2 2 0 0 1-2-2v-3" />
    <path d="m12 7 4.5 2.5v5L12 17l-4.5-2.5v-5z" /><path d="m7.5 9.5 4.5 2.5 4.5-2.5M12 12v5" />
  </svg>
);
export const ShieldCheckIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M12 3 5 5.8v5.4c0 4.3 2.9 8 7 9.8 4.1-1.800 7-5.5 7-9.800V5.800z" /><path d="m9 12 2.200 2.200L15.200 10" /></svg>
);
export const RulerIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><rect x="2.500" y="8" width="19" height="8" rx="1.500" /><path d="M6.500 8v3M10 8v4M13.500 8v3M17 8v4" /></svg>
);
export const InfoIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><circle cx="12" cy="12" r="9" /><path d="M12 11v5M12 7.800v.2" /></svg>
);
export const CloseIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M6 6l12 12M18 6 6 18" /></svg>
);
export const ChevronIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="m9 5 7 7-7 7" /></svg>
);
export const ImageIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><rect x="3" y="4" width="18" height="16" rx="2" /><circle cx="9" cy="10" r="1.600" /><path d="m4 18 5.500-5 4 3.500 2.500-2 4 3.500" /></svg>
);
export const CheckIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="m5 12.500 4.500 4.500L19 7.500" /></svg>
);
export const TrashIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M4 7h16M9 7V4.500h6V7M6.500 7l1 13h9l1-13" /></svg>
);
export const StoreIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M4 10v10h16V10M3 10l1.500-6h15L21 10a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-6 0zM10 20v-5h4v5" /></svg>
);
export const PhoneIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><rect x="7" y="2.500" width="10" height="19" rx="2" /><path d="M11 18.500h2" /></svg>
);
/** My room: a floor plan of four rooms, with a small front door in proportion to them. */
export const RoomIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}>
    <path d="M14 21H4.5A1.5 1.5 0 0 1 3 19.5v-15A1.5 1.5 0 0 1 4.5 3h15A1.5 1.5 0 0 1 21 4.5v15a1.5 1.5 0 0 1-1.5 1.5h-1" />
    <path d="M3 13h7v8M14 3v6M14 13h7" />
    <path d="M14 21v-4.5a4.5 4.5 0 0 1 4.5 4.5" />
  </svg>
);
export const BackIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M15 5l-7 7 7 7" /></svg>
);

/** The logo: a short length of yellow tape. Yellow is kept for measuring tools and this mark. */
export const TapeLogo = ({ size = 28 }: { size?: number }) => (
  <svg width={size} height={size} viewBox="0 0 26 26" aria-hidden="true">
    <rect x="1" y="7" width="24" height="12" rx="3" fill="var(--color-tape)" />
    <path d="M5 7v5M9 7v3M13 7v5M17 7v3M21 7v5" stroke="var(--color-ink)" strokeWidth="1.6" />
  </svg>
);

/** The one big result on a screen: a tick or a cross in a filled circle. Inline statuses use a plain CheckIcon. */
export const TickCircle = ({ size = 32, fill = "var(--color-ok)" }: { size?: number; fill?: string }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" className="shrink-0">
    <circle cx="12" cy="12" r="11" fill={fill} />
    <path d="M7 12.5l3.2 3.2L17 9" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);
export const CrossCircle = ({ size = 32, fill = "var(--color-bad)" }: { size?: number; fill?: string }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" className="shrink-0">
    <circle cx="12" cy="12" r="11" fill={fill} />
    <path d="M8.5 8.5l7 7M15.5 8.5l-7 7" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" />
  </svg>
);
export const CrossIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M7 7l10 10M17 7 7 17" /></svg>
);
export const BagIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M5 8h14l-1 12H6z" /><path d="M9 8V6a3 3 0 0 1 6 0v2" /></svg>
);
export const PersonIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><circle cx="12" cy="9" r="3.5" /><path d="M5.5 19c1.2-3 3.7-4.5 6.5-4.5s5.3 1.5 6.5 4.5" /></svg>
);
export const EditIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M4 20h4L19 9l-4-4L4 16z" /></svg>
);
export const TurnIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M20 12a8 8 0 1 1-2.3-5.7" /><path d="M20 4v5h-5" /></svg>
);
export const HeartIcon = ({ size, filled, ...p }: P & { filled?: boolean }) => (
  <svg {...base(size, p)} fill={filled ? "currentColor" : "none"}><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z" /></svg>
);
export const PlusIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M12 5v14M5 12h14" /></svg>
);
export const MoreIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)} fill="currentColor" stroke="none"><circle cx="5.5" cy="12" r="1.8" /><circle cx="12" cy="12" r="1.8" /><circle cx="18.5" cy="12" r="1.8" /></svg>
);
export const CopyIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><rect x="8" y="8" width="12" height="12" rx="2" /><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2" /></svg>
);
export const UploadIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M12 15V4M7.5 8.5 12 4l4.5 4.5" /><path d="M4 14v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4" /></svg>
);
export const BellIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M6 16V11a6 6 0 0 1 12 0v5l1.500 2h-15z" /><path d="M10 20.500a2 2 0 0 0 4 0" /></svg>
);
export const BulbIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M9 18h6M10 21h4" /><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z" /></svg>
);
export const CameraIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M4 8h3l2-3h6l2 3h3v11H4z" /><circle cx="12" cy="13" r="3.500" /></svg>
);
/** a bank card, for the size check */
export const CardIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><rect x="2.500" y="5.500" width="19" height="13" rx="2" /><path d="M2.500 9.500h19M6 15h4" /></svg>
);
/** an A4 sheet, for the size check */
export const SheetIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M6 2.500h8.500L19 7v14.500H6z" /><path d="M14.500 2.500V7H19" /></svg>
);
/** crossed-out eye: hidden or blurred */
export const EyeOffIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}><path d="M3 3l18 18M10.600 6.100A10 10 0 0 1 12 6c5 0 9 6 9 6a17 17 0 0 1-2.600 3.200M6.600 7.600C4.300 9.200 3 12 3 12s4 6 9 6a9 9 0 0 0 4-.900" /></svg>
);
/** 3D scan: a cube inside the camera's corners, with the scan line across it */
export const ScanIcon = ({ size, ...p }: P) => (
  <svg {...base(size, p)}>
    <path d="M3 8V5a2 2 0 0 1 2-2h3M16 3h3a2 2 0 0 1 2 2v3M21 16v3a2 2 0 0 1-2 2h-3M8 21H5a2 2 0 0 1-2-2v-3" />
    <path d="m12 6.5 5 2.75v5.5L12 17.5l-5-2.75v-5.5z" /><path d="M7 9.25 12 12l5-2.75M12 12v5.5" />
    <path d="M2.5 12h2M19.5 12h2" strokeDasharray="1 1.6" />
  </svg>
);

