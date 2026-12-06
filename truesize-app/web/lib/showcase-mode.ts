export const SHOWCASE = process.env.NEXT_PUBLIC_TRUESIZE_SHOWCASE === "1";
export const SHOWCASE_LISTING_ID = 999999;
export const LOCAL_ONLY = "Run TrueSize locally to use this feature.";

export function roomHref(id: string, item?: string | null) {
  const query = new URLSearchParams();
  if (SHOWCASE) query.set("room", id);
  if (item) query.set("item", item);
  return `/room/${SHOWCASE ? "plan" : id}${query.size ? `?${query}` : ""}`;
}
