"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCart } from "@/lib/cart";
import { BagIcon, CartIcon, PersonIcon, RoomIcon } from "./icons";

/** The phone tab bar shows on the buyer's main pages. Product pages have their own buy bar, and the seller
 *  pages their own steps, so it stays off there. */
export const showsTabBar = (path: string) =>
  path === "/" || ["/room", "/me", "/cart", "/compare"].some(p => path === p || path.startsWith(`${p}/`));

export default function TabBar() {
  const path = usePathname();
  const { count } = useCart();
  if (!showsTabBar(path)) return null;
  const tabs = [
    { href: "/", label: "Shop", Icon: BagIcon, on: path === "/" || path.startsWith("/compare") },
    { href: "/room", label: "My room", Icon: RoomIcon, on: path.startsWith("/room") },
    { href: "/cart", label: "Cart", Icon: CartIcon, on: path.startsWith("/cart") },
    { href: "/me", label: "Me", Icon: PersonIcon, on: path.startsWith("/me") },
  ] as const;
  return (
    <>
      {/* keeps the end of the page clear of the floating bar */}
      <div aria-hidden="true" className="h-[calc(var(--tabbar-space)+16px)] md:hidden" />
      {/* a light pill floating above the page; the tab you are on is a dark pill inside it */}
      <nav aria-label="Main" className="fixed bottom-[var(--tabbar-bottom)] left-1/2 z-30 -translate-x-1/2 rounded-full bg-surface p-[5px] shadow-float ring-1 ring-inset ring-card-line md:hidden">
        <ul className="flex gap-0.5">
          {tabs.map(({ href, label, Icon, on }) => (
            <li key={href}>
              <Link href={href} aria-current={on ? "page" : undefined}
                className={`flex h-[52px] w-[72px] flex-col items-center justify-center gap-0.5 rounded-full text-[11.5px] ${on ? "bg-ink font-bold text-white" : "font-semibold text-ink hover:bg-page"}`}>
                <span className="relative">
                  <Icon size={22} strokeWidth={on ? 2 : 1.8} />
                  {href === "/cart" && count > 0 && (
                    <span className="num absolute -right-3 -top-1.5 min-w-[18px] rounded-full bg-brand px-1 text-center text-[11px] font-bold leading-[18px] text-white">
                      {count}<span className="sr-only"> item{count === 1 ? "" : "s"}</span>
                    </span>
                  )}
                </span>
                {label}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
    </>
  );
}
