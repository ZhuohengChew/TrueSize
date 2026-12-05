"use client";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { useCart } from "@/lib/cart";
import { BagIcon, CartIcon, HeartIcon, PersonIcon, RoomIcon, SearchIcon, StoreIcon, TapeLogo } from "./icons";
import { showsTabBar } from "./TabBar";

/** compact: the phone's buyer header, where the search field needs the room, shows the tape mark alone */
function Logo({ compact }: { compact: boolean }) {
  return (
    <Link href="/" className="flex h-11 shrink-0 items-center gap-2 text-[20px] font-extrabold tracking-tight text-ink" aria-label="TrueSize home">
      <TapeLogo /><span className={compact ? "hidden sm:inline" : ""}>TrueSize</span>
    </Link>
  );
}

/** Laptop buyer pages: Shop and My room as links with an icon; the page you are on is in brand colour with a
 *  line under it. Phones have these in the tab bar. Sell is not one of them: it sits apart, on the right. */
function MainNav({ path }: { path: string }) {
  // the shop, its products and compare; the cart and Me are not part of it
  const shop = path === "/" || ["/product", "/compare"].some(p => path.startsWith(p));
  const items = [
    { href: "/", label: "Shop", Icon: BagIcon, on: shop },
    { href: "/room", label: "My room", Icon: RoomIcon, on: path.startsWith("/room") },
  ] as const;
  return (
    <nav aria-label="Main" className="hidden self-stretch md:flex md:gap-1">
      {items.map(({ href, label, Icon, on }) => (
        <Link key={href} href={href} aria-current={on ? "page" : undefined}
          className={`flex items-center gap-2 whitespace-nowrap border-b-[3px] px-3 pt-[3px] text-[15px] transition-colors ${
            on ? "border-brand font-bold text-brand" : "border-transparent font-semibold text-ink hover:text-brand-dark"}`}>
          <Icon size={20} strokeWidth={on ? 2 : 1.8} />{label}
        </Link>
      ))}
    </nav>
  );
}

function SearchBox() {
  const router = useRouter();
  const params = useSearchParams();
  const urlQ = params.get("q") || "";
  const [q, setQ] = useState(urlQ);
  const [seen, setSeen] = useState(urlQ);
  if (seen !== urlQ) { setSeen(urlQ); setQ(urlQ); }  // follow the URL (back button, cleared search)
  return (
    <form
      role="search"
      className="flex h-12 min-w-0 items-center gap-2.5 rounded-xl bg-surface px-3.5 text-muted ring-1 ring-inset ring-line focus-within:ring-ink md:h-11"
      onSubmit={e => {
        e.preventDefault();
        const next = new URLSearchParams();
        if (q.trim()) next.set("q", q.trim());
        router.push(next.size ? `/?${next}` : "/");
      }}
    >
      <SearchIcon size={20} />
      <input
        value={q} onChange={e => setQ(e.target.value)} type="search" enterKeyHint="search"
        placeholder="Search products" aria-label="Search products"
        className="h-full min-w-0 flex-1 bg-transparent text-[15px] text-ink outline-none placeholder:text-muted"
      />
    </form>
  );
}

export default function Header() {
  const path = usePathname();
  const seller = path.startsWith("/seller");
  const tabs = showsTabBar(path);  // phone: Shop, My room, Cart and Me sit in the tab bar
  const { count } = useCart();
  const me = (
    <Link href="/me" aria-label="Me" aria-current={path.startsWith("/me") ? "page" : undefined}
      className="hidden h-11 w-11 shrink-0 place-items-center rounded-full bg-sunken text-ink hover:ring-1 hover:ring-line md:grid">
      <PersonIcon size={22} />
    </Link>
  );
  return (
    <header className="sticky top-0 z-30 border-b border-line bg-surface">
      <div className="mx-auto flex max-w-6xl items-center gap-x-3 px-4 py-2.5 md:h-[68px] md:gap-x-4 md:py-0 lg:gap-x-6">
        <Logo compact={!seller} />
        {seller ? (
          // seller pages: a plain "Seller" tag and a way back, no switch
          <>
            <span className="-ml-1 grid h-7 shrink-0 place-items-center rounded-lg bg-sunken px-2.5 text-[13px] font-bold text-ink md:-ml-3">Seller</span>
            <div className="ml-auto flex shrink-0 items-center gap-2">
              <Link href="/" className="flex h-11 items-center gap-2 rounded-xl px-3.5 text-sm font-semibold text-ink ring-1 ring-inset ring-line hover:ring-ink">
                <BagIcon size={20} /><span className="md:hidden">Shop</span><span className="max-md:hidden">Back to shop</span>
              </Link>
              {me}
            </div>
          </>
        ) : (
          <>
            <MainNav path={path} />
            <div className="min-w-0 flex-1 md:max-w-[420px]">
              <Suspense fallback={<div className="h-12 rounded-xl bg-surface ring-1 ring-inset ring-line md:h-11" />}><SearchBox /></Suspense>
            </div>
            <div className={`shrink-0 items-center gap-1 md:ml-auto md:flex ${tabs ? "hidden" : "flex"}`}>
              {/* tablets show the icon alone, so the search field keeps its room */}
              <Link href="/seller" title="Sell" className="hidden h-11 min-w-11 items-center justify-center gap-2 rounded-xl text-sm font-semibold text-ink hover:bg-page md:flex lg:px-3">
                <StoreIcon size={20} /><span className="max-lg:sr-only">Sell</span>
              </Link>
              <span aria-hidden="true" className="mx-1.5 hidden h-6 w-px bg-line lg:block" />
              <Link href="/me#saved" aria-label="Saved" className="grid h-11 w-11 place-items-center rounded-xl text-ink hover:bg-page">
                <HeartIcon size={23} />
              </Link>
              <Link href="/cart" aria-label={`Cart, ${count} item${count === 1 ? "" : "s"}`}
                className="relative grid h-11 w-11 place-items-center rounded-xl text-ink hover:bg-page">
                <CartIcon size={24} />
                {count > 0 && (
                  <span className="num absolute right-0.5 top-0.5 min-w-[18px] rounded-full bg-brand px-1 text-center text-[11px] font-bold leading-[18px] text-white">
                    {count}
                  </span>
                )}
              </Link>
              {me}
            </div>
          </>
        )}
      </div>
    </header>
  );
}
