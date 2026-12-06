import { Suspense } from "react";
import RoomView from "@/components/RoomView";

export function generateStaticParams() {
  return [{ id: "plan" }];
}

export default function RoomPlanPage() {
  return <Suspense fallback={null}><RoomView /></Suspense>;
}
