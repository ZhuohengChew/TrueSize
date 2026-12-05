"use client";
import { useEffect, useRef, useState, type ReactNode } from "react";

/** Press and hold to confirm a big action. A fill runs across the button; letting go before it is full cancels,
 *  so a stray tap does nothing. Keyboard: hold Space or Enter. */
export default function HoldButton({ onConfirm, children, className = "", fill = "bg-white/25", disabled, ms = 1000 }: {
  onConfirm: () => void; children: ReactNode; className?: string; fill?: string; disabled?: boolean; ms?: number;
}) {
  const [holding, setHolding] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);
  const stop = () => {
    if (timer.current) clearTimeout(timer.current);
    timer.current = null;
    setHolding(false);
  };
  const start = () => {
    if (disabled || timer.current) return;
    setHolding(true);
    timer.current = setTimeout(() => { timer.current = null; setHolding(false); onConfirm(); }, ms);
  };
  return (
    <button
      type="button" disabled={disabled}
      onPointerDown={e => { if (e.button === 0) start(); }}
      onPointerUp={stop} onPointerLeave={stop} onPointerCancel={stop}
      onKeyDown={e => { if ((e.key === " " || e.key === "Enter") && !e.repeat) { e.preventDefault(); start(); } }}
      onKeyUp={e => { if (e.key === " " || e.key === "Enter") stop(); }}
      onBlur={stop}
      onContextMenu={e => e.preventDefault()}
      className={`relative touch-none select-none overflow-hidden [-webkit-touch-callout:none] ${className}`}
    >
      <span aria-hidden="true" className={`absolute inset-y-0 left-0 ${fill}`}
        style={{ width: holding ? "100%" : "0%", transition: holding ? `width ${ms}ms linear` : "width 150ms ease-out" }} />
      <span className="relative">{children}</span>
    </button>
  );
}
