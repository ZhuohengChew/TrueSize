export const rm = (n: number) =>
  "RM" + n.toLocaleString("en-MY", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

/** Half up to 0.1 cm after dropping float noise, so 63.5 mm reads "6.4" whether it came from the
 *  seller's form or was measured from the 3D file (63.50000001). toFixed alone gave 6.3 for one, 6.4 for the other. */
const num = (mm: number) => {
  const v = Math.round(Math.round(mm * 1000) / 1000) / 10;
  return v >= 100 ? Math.round(v).toString() : v.toFixed(1);
};

/** mm to a short label: 42.5 mm -> "4.3 cm", 1820 mm -> "182 cm" */
export const cm = (mm: number) => `${num(mm)} cm`;

export const sizeLine = (s: [number, number, number]) => `${num(s[0])} × ${num(s[1])} × ${num(s[2])} cm`;

/** What buyers call the three measured sides [length, width, height]. The longer side on the floor (rule 8's
 *  length) is shown as the width: it is the side the fit check lays along the buyer's gap or wall. */
export const WDH = ["Width", "Depth", "Height"] as const;

export const pct = (x: number) => `${x >= 0 ? "+" : "−"}${Math.abs(x * 100).toFixed(1)}%`;

/** A lamp's cord can make its measured length much larger than its base. */
export const surfaceFor = (lengthMm: number, category: string) => {
  if (category === "Lighting") return "table or floor";
  return lengthMm < 450 ? "desk or table" : "floor";
};
