"use client";
import { useState } from "react";

/** Common product colours. The palette is what sellers see first; a hex code and the phone's own colour picker
 *  are under "More colour options" for a seller who knows the exact colour. */
export const PALETTE: { name: string; hex: string }[] = [
  { name: "Black", hex: "#222222" }, { name: "White", hex: "#f4f4f0" }, { name: "Grey", hex: "#8c8c8c" },
  { name: "Silver", hex: "#c4c4c4" }, { name: "Beige", hex: "#d9c7a6" }, { name: "Brown", hex: "#7a5235" },
  { name: "Navy", hex: "#1f2f5a" }, { name: "Blue", hex: "#3f6fb5" }, { name: "Light blue", hex: "#a9c4d6" },
  { name: "Green", hex: "#4f7a4a" }, { name: "Red", hex: "#b53a32" }, { name: "Pink", hex: "#e3a5b5" },
  { name: "Yellow", hex: "#e7c444" }, { name: "Orange", hex: "#e07a2e" },
];

/** "#7A7A6E", "7a7a6e" or "#7a7" -> "#7a7a6e"; anything else -> null. Same rule as the backend's clean_hex. */
export function cleanHex(v: string): string | null {
  let s = v.trim().toLowerCase().replace(/^#/, "");
  if (s.length === 3) s = s.split("").map(c => c + c).join("");
  return /^[0-9a-f]{6}$/.test(s) ? `#${s}` : null;
}

/** A round colour sample. No colour yet: a light stripe pattern. */
export function Swatch({ hex, size = 24 }: { hex: string | null; size?: number }) {
  return (
    <span aria-hidden className="inline-block shrink-0 rounded-full border border-line"
      style={{ width: size, height: size, background: hex ?? "repeating-linear-gradient(45deg,#eee 0 4px,#fff 4px 8px)" }} />
  );
}

/** onPick gets the hex code, and the palette name when the seller tapped a palette colour. */
export default function ColourPicker({ idPrefix, value, onPick, photoHex }: {
  idPrefix: string; value: string | null; onPick: (hex: string, name?: string) => void; photoHex?: string | null;
}) {
  const [draft, setDraft] = useState<string | null>(null);
  const [bad, setBad] = useState(false);
  const text = draft ?? (value ? value.toUpperCase() : "");
  const pick = (hex: string, name?: string) => { onPick(hex, name); setDraft(null); setBad(false); };
  const commit = () => {
    if (draft == null) return;
    if (!draft.trim()) { setDraft(null); setBad(false); return; }  // an emptied field puts the current colour back
    const h = cleanHex(draft);
    if (h) pick(h); else setBad(true);
  };
  const named = PALETTE.find(c => c.hex === value);

  return (
    <div>
      <div className="flex flex-wrap gap-0.5" role="group" aria-label="Colour">
        {PALETTE.map(c => (
          <button key={c.hex} type="button" onClick={() => pick(c.hex, c.name)} aria-label={c.name} aria-pressed={value === c.hex}
            title={c.name} className={`grid h-11 w-11 place-items-center rounded-full ${value === c.hex ? "ring-2 ring-ink" : ""}`}>
            <Swatch hex={c.hex} size={30} />
          </button>
        ))}
      </div>
      <p className="mt-1 flex items-center gap-2 text-xs text-muted">
        <Swatch hex={value} size={14} />
        {value ? `${named?.name ?? "Custom"} · ${value.toUpperCase()}` : "None picked. Leave it, and it is taken from your front photo."}
      </p>
      <details className="mt-2">
        <summary className="flex h-11 cursor-pointer items-center text-sm font-bold text-price">More colour options</summary>
        <div className="mt-2 grid gap-3 sm:grid-cols-2">
          <div>
            <label htmlFor={`${idPrefix}-hex`} className="mb-1 block text-xs font-semibold">Hex code</label>
            <div className="flex items-center gap-2">
              <Swatch hex={cleanHex(text) ?? value} size={28} />
              <input id={`${idPrefix}-hex`} value={text} maxLength={7} placeholder="#7A7A6E" spellCheck={false} autoComplete="off"
                onChange={e => { setDraft(e.target.value); setBad(false); }} onBlur={commit}
                onKeyDown={e => { if (e.key === "Enter") { e.preventDefault(); commit(); } }}
                className={`h-11 w-full rounded-xl border bg-surface px-3 font-mono text-sm uppercase outline-none focus:border-ink ${bad ? "border-bad" : "border-line"}`} />
            </div>
            {bad && <p role="alert" className="mt-1 text-xs text-bad">Use 6 hex digits, for example #7A7A6E.</p>}
          </div>
          <div>
            <label htmlFor={`${idPrefix}-picker`} className="mb-1 block text-xs font-semibold">Colour picker</label>
            <input id={`${idPrefix}-picker`} type="color" value={value ?? "#8c8c8c"} onChange={e => pick(e.target.value)}
              className="h-11 w-full cursor-pointer rounded-xl border border-line bg-surface p-1" />
          </div>
          {photoHex && (
            <button type="button" onClick={() => pick(photoHex)}
              className="flex h-11 items-center gap-2 rounded-xl border border-line px-3 text-sm font-semibold hover:border-ink sm:col-span-2">
              <Swatch hex={photoHex} size={20} />Use the colour from your front photo
            </button>
          )}
        </div>
      </details>
    </div>
  );
}
