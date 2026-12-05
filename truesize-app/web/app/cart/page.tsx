"use client";
import Link from "next/link";
import { removeFromCart, setQty, useCart } from "@/lib/cart";
import { rm } from "@/lib/format";
import { CartIcon, TrashIcon } from "@/components/icons";

export default function CartPage() {
  const { items, total, count } = useCart();
  if (!items.length) {
    return (
      <div className="mx-auto max-w-md px-4 py-20 text-center">
        <span className="mx-auto grid h-16 w-16 place-items-center rounded-full bg-brand-soft text-brand-dark"><CartIcon size={30} /></span>
        <h1 className="mt-4 text-lg font-bold">Your cart is empty</h1>
        <p className="mt-1 text-sm text-muted">Try a product in your room first, then add it here.</p>
        <Link href="/" className="mt-5 inline-grid h-12 place-items-center rounded-xl bg-brand px-6 text-sm font-bold text-white">Browse products</Link>
      </div>
    );
  }
  return (
    <div className="mx-auto max-w-3xl px-3 py-4 pb-28 sm:px-4">
      <h1 className="mb-3 text-[22px] font-extrabold tracking-tight">Cart</h1>
      <ul className="space-y-2">
        {items.map(i => (
          <li key={i.id} className="flex gap-3 rounded-2xl bg-surface p-3 ring-1 ring-inset ring-card-line">
            <Link href={`/product/${i.id}`} className="h-20 w-20 shrink-0 overflow-hidden rounded-xl border border-line bg-surface">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              {i.cover_url && <img src={i.cover_url} alt="" className="h-full w-full object-contain" />}
            </Link>
            <div className="flex min-w-0 flex-1 flex-col">
              <Link href={`/product/${i.id}`} className="line-clamp-2 text-sm">{i.title}</Link>
              <div className="mt-auto flex items-center justify-between pt-2">
                <span className="num font-extrabold text-price">{rm(i.price)}</span>
                <div className="flex items-center gap-2">
                  <div className="flex items-center rounded-xl border border-line">
                    <button onClick={() => setQty(i.id, i.qty - 1)} disabled={i.qty <= 1} aria-label="One less" className="h-11 w-11 text-lg disabled:text-line">−</button>
                    <span className="num w-6 text-center text-sm font-semibold" aria-label="Quantity">{i.qty}</span>
                    <button onClick={() => setQty(i.id, i.qty + 1)} aria-label="One more" className="h-11 w-11 text-lg">+</button>
                  </div>
                  <button onClick={() => removeFromCart(i.id)} aria-label={`Remove ${i.title}`} className="grid h-11 w-11 place-items-center rounded-xl text-muted hover:text-ink">
                    <TrashIcon size={18} />
                  </button>
                </div>
              </div>
            </div>
          </li>
        ))}
      </ul>
      {/* phone: a card floating just above the tab bar; laptop: a bar along the bottom */}
      <div className="fixed inset-x-3 bottom-[calc(var(--tabbar-space)+10px)] z-20 rounded-2xl bg-surface shadow-float ring-1 ring-inset ring-card-line md:inset-x-0 md:bottom-0 md:rounded-none md:border-t md:border-line md:shadow-none md:ring-0">
        <div className="mx-auto flex max-w-3xl items-center justify-between gap-3 px-4 pb-3 pt-3 md:pb-[max(12px,env(safe-area-inset-bottom))]">
          <div>
            <p className="text-xs text-muted">Total ({count} item{count === 1 ? "" : "s"})</p>
            <p className="num text-[22px] font-extrabold text-price">{rm(total)}</p>
          </div>
          {/* checkout is not built yet: the button looks ready and does nothing */}
          <button type="button" className="h-12 rounded-xl bg-brand px-8 text-sm font-bold text-white hover:bg-brand-dark">Check out</button>
        </div>
      </div>
    </div>
  );
}
