"use client";
import { useEffect, useRef, type ReactNode } from "react";
import { CloseIcon } from "./icons";

/** Bottom sheet on phones, centred dialog on larger screens. */
export default function Sheet({ open, onClose, title, children }: {
  open: boolean; onClose: () => void; title: string; children: ReactNode;
}) {
  const panel = useRef<HTMLDivElement>(null);
  // the latest onClose, so a parent passing a new function each render does not reopen the dialog and take the
  // focus away from the field being typed in
  const close = useRef(onClose);
  useEffect(() => { close.current = onClose; });
  useEffect(() => {
    if (!open) return;
    const before = document.activeElement as HTMLElement | null;
    panel.current?.focus();
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") close.current(); };
    document.addEventListener("keydown", onKey);
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = overflow;
      before?.focus?.();
    };
  }, [open]);
  if (!open) return null;
  return (
    // m-0: a parent's space-y would give the overlay a bottom margin, leaving the end of the screen uncovered
    <div className="fixed inset-0 z-50 m-0 flex items-end justify-center sm:items-center sm:p-6">
      <div className="sheet-backdrop absolute inset-0 bg-ink/45" onClick={onClose} />
      <div
        ref={panel} role="dialog" aria-modal="true" aria-label={title} tabIndex={-1}
        className="sheet-panel relative max-h-[88dvh] w-full overflow-y-auto rounded-t-[20px] bg-surface pb-[max(16px,env(safe-area-inset-bottom))] shadow-float outline-none sm:max-w-md sm:rounded-[20px]"
      >
        <div className="sticky top-0 z-10 flex items-center justify-between bg-surface px-5 pb-2 pt-4">
          <h2 className="text-[17px] font-bold">{title}</h2>
          <button onClick={onClose} aria-label="Close" className="-mr-2 grid h-11 w-11 place-items-center rounded-xl text-muted hover:bg-page hover:text-ink">
            <CloseIcon size={22} />
          </button>
        </div>
        <div className="px-5 pb-2">{children}</div>
      </div>
    </div>
  );
}
