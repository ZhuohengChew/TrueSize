import type { ReactNode } from "react";

/** The four photo rules as pictures: a good example, with a small crossed-out bad one in the corner. Pictures
 *  with a short caption are read; a list of rules is not (Nielsen Norman Group, mobile instructions). */

const Good = () => (
  <g><circle cx="20" cy="102" r="10" fill="#3e7b57" /><path d="M15 102l4 4 7-8" fill="none" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" /></g>
);
const Bad = ({ x }: { x: number }) => (
  <g><circle cx={x + 46} cy="10" r="7" fill="#b3261e" /><path d={`M${x + 43} 7l6 6M${x + 49} 7l-6 6`} stroke="#fff" strokeWidth="1.8" strokeLinecap="round" /></g>
);
const Chair = ({ x = 58, y = 48 }: { x?: number; y?: number }) => (
  <g><rect x={x} y={y} width="54" height="30" rx="6" fill="#8f9db3" /><rect x={x + 4} y={y + 30} width="5" height="9" fill="#5c6678" /><rect x={x + 45} y={y + 30} width="5" height="9" fill="#5c6678" /></g>
);

const TIPS: { caption: string; short: string; alt: string; art: ReactNode }[] = [
  {
    caption: "Plain floor and wall", short: "Plain floor",
    alt: "Good: a chair on a plain floor. Bad: the chair among other things.",
    art: (<>
      <rect width="173" height="120" fill="#3a3f4a" /><rect y="80" width="173" height="40" fill="#4f4842" /><Chair /><Good />
      <rect x="117" y="8" width="48" height="36" rx="6" fill="#2c3039" stroke="#ffb4a6" strokeWidth="1.5" />
      <rect x="123" y="20" width="9" height="18" rx="2" fill="#c9a26b" /><rect x="134" y="26" width="16" height="10" rx="2" fill="#8f9db3" />
      <circle cx="157" cy="24" r="5" fill="#5d8a5f" /><rect x="154" y="28" width="6" height="10" fill="#7a5a43" /><Bad x={117} />
    </>),
  },
  {
    caption: "Phone level with the product", short: "Level with it",
    alt: "Good: the phone level with the product. Bad: the phone pointing down from above.",
    art: (<>
      <rect width="173" height="120" fill="#2c3039" /><rect y="94" width="173" height="26" fill="#3b3733" /><Chair x={98} y={54} />
      <rect x="22" y="58" width="7" height="26" rx="2" fill="#fff" /><path d="M32 71H96" stroke="#7be0b0" strokeWidth="2" strokeDasharray="4 4" /><Good />
      <rect x="117" y="8" width="48" height="36" rx="6" fill="#22252d" stroke="#ffb4a6" strokeWidth="1.5" />
      <rect x="143" y="30" width="16" height="9" rx="2" fill="#8f9db3" /><rect x="123" y="12" width="4" height="12" rx="1" fill="#fff" transform="rotate(-50 125 18)" />
      <path d="M129 20L145 30" stroke="#ffb4a6" strokeWidth="1.5" strokeDasharray="3 3" /><Bad x={117} />
    </>),
  },
  {
    caption: "Whole product in the frame", short: "Whole product",
    alt: "Good: the whole product inside the frame with space around it. Bad: the product cut off at the edges.",
    art: (<>
      <rect width="173" height="120" fill="#3a3f4a" /><rect y="84" width="173" height="36" fill="#4f4842" />
      <path d="M28 30V18h12M133 18h12v12M145 90v12h-12M40 102H28V90" fill="none" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" />
      <Chair x={60} y={50} /><Good />
      <rect x="117" y="8" width="48" height="36" rx="6" fill="#2c3039" stroke="#ffb4a6" strokeWidth="1.5" />
      <rect x="117" y="18" width="48" height="20" fill="#8f9db3" /><path d="M123 16v-4h4M159 12h4v4M163 36v4h-4M127 40h-4v-4" fill="none" stroke="#fff" strokeWidth="1.5" /><Bad x={117} />
    </>),
  },
  {
    caption: "Walk around it, don't turn it", short: "Walk around it",
    alt: "Seen from above. Good: you walk around the product. Bad: the product is turned.",
    art: (<>
      <rect width="173" height="120" fill="#2c3039" />
      <ellipse cx="86" cy="64" rx="58" ry="40" fill="none" stroke="#fff" strokeOpacity="0.7" strokeWidth="2" strokeDasharray="4 6" />
      <rect x="72" y="52" width="28" height="24" rx="3" fill="#8f9db3" /><circle cx="86" cy="104" r="6" fill="#f5c400" />
      <path d="M136 40l8 6-8 5" fill="none" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" /><Good />
      <rect x="117" y="8" width="48" height="36" rx="6" fill="#22252d" stroke="#ffb4a6" strokeWidth="1.5" />
      <rect x="134" y="19" width="14" height="14" rx="2" fill="#8f9db3" transform="rotate(25 141 26)" />
      <path d="M128 26a13 13 0 0 1 24-7" fill="none" stroke="#ffb4a6" strokeWidth="1.5" /><path d="M150 14l2 5-5 1" fill="none" stroke="#ffb4a6" strokeWidth="1.5" strokeLinecap="round" /><Bad x={117} />
    </>),
  },
];

/** dark: inside the camera, two big cards a row. compact: on the Photos page, four small pictures in one row
 *  with short captions (the full caption stays in the picture's description). */
export default function PhotoTips({ tone = "light", compact = false }: { tone?: "light" | "dark"; compact?: boolean }) {
  const card = tone === "dark" ? "bg-[#22252d] text-white" : "bg-surface ring-1 ring-inset ring-card-line";
  if (compact) {
    return (
      <ul className="grid grid-cols-4 gap-2">
        {TIPS.map(t => (
          <li key={t.caption} className="flex flex-col gap-1.5">
            <svg viewBox="0 0 173 120" className="block w-full overflow-hidden rounded-xl" role="img" aria-label={t.alt}>{t.art}</svg>
            <p className="text-center text-[12px] font-bold leading-tight">{t.short}</p>
          </li>
        ))}
      </ul>
    );
  }
  return (
    <ul className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      {TIPS.map(t => (
        <li key={t.caption} className={`overflow-hidden rounded-2xl ${card}`}>
          <svg viewBox="0 0 173 120" className="block w-full" role="img" aria-label={t.alt}>{t.art}</svg>
          <p className="px-2.5 pb-2.5 pt-2 text-[13.5px] font-bold leading-snug">{t.caption}</p>
        </li>
      ))}
    </ul>
  );
}
