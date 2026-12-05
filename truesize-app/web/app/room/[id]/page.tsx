import { Suspense } from "react";
import RoomView from "@/components/RoomView";

export default function RoomPlanPage() {
  return <Suspense fallback={null}><RoomView /></Suspense>;
}
