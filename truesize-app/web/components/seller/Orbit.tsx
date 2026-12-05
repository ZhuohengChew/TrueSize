import { VIEW_NAME, type SideState, type View } from "@/lib/sides";

/** Where the camera stands for each photo: the product with a ring round it, a spot on the ring for each side,
 *  one above for the top and one under it for the bottom (turn the product over). Same colours as the side row.
 *  Seen from the front, the product's left is on the right. */
const SPOT: Record<View, [number, number]> = {
  front: [105, 142], left: [189, 108], back: [105, 74], right: [21, 108], top: [110, 36], bottom: [60, 182],
};
/** where "You" goes next to each spot, clear of the box and the other spots */
const LABEL: Record<View, [number, number, "start" | "middle" | "end"]> = {
  front: [105, 177, "middle"], left: [189, 143, "middle"], right: [21, 143, "middle"],
  back: [86, 66, "end"], top: [128, 43, "start"], bottom: [78, 189, "start"],
};
/** dark: on the camera. light: on a light card (the Photos page). */
export default function Orbit({ states, size = 120, label, tone = "dark" }: {
  states: Partial<Record<View, SideState>>; size?: number; label?: boolean; tone?: "dark" | "light";
}) {
  const ink = tone === "dark" ? "#fff" : "#1f2433";
  const FILL: Record<SideState, string> = { done: "#3e7b57", retake: "#d9483b", now: ink, todo: "none" };
  const now = (Object.keys(states) as View[]).find(v => states[v] === "now");
  const spot = (v: View) => {
    const s = states[v];
    if (!s) return null;
    const [x, y] = SPOT[v];
    return s === "todo"
      ? <circle key={v} cx={x} cy={y} r="12" fill="none" stroke={ink} strokeOpacity="0.7" strokeWidth="3" strokeDasharray={v === "bottom" ? "5 4" : undefined} />
      : <circle key={v} cx={x} cy={y} r={s === "now" ? 16 : 13} fill={FILL[s]} />;
  };
  return (
    <svg width={size} height={(size * 200) / 210} viewBox="0 0 210 200" role="img"
      aria-label={now ? `Where to stand: the ${VIEW_NAME[now].toLowerCase()} spot` : "Where the photos are taken from"}>
      <ellipse cx="105" cy="108" rx="84" ry="34" fill="none" stroke={ink} strokeOpacity="0.35" strokeWidth="2.5" strokeDasharray="4 7" />
      {spot("back")}
      <polygon points="89,96 99,86 131,86 121,96" fill="#a9b5c7" />
      <polygon points="121,96 131,86 131,110 121,120" fill="#5c6a80" />
      <rect x="89" y="96" width="32" height="24" fill="#8f9db3" />
      {states.top && <path d="M110 82V50" stroke={ink} strokeOpacity="0.4" strokeWidth="2" strokeDasharray="2 3" />}
      {states.bottom && <path d="M95 122L66 172" stroke={ink} strokeOpacity="0.4" strokeWidth="2" strokeDasharray="2 3" />}
      {(["top", "front", "left", "right", "bottom"] as View[]).map(spot)}
      {label && now && (
        <text x={LABEL[now][0]} y={LABEL[now][1]} textAnchor={LABEL[now][2]} fill={ink}
          fontSize="20" fontWeight="800" fontFamily="inherit">You</text>
      )}
    </svg>
  );
}
