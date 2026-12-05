import { Suspense } from "react";
import RoomList from "@/components/RoomList";

export default function RoomPage() {
  return <Suspense fallback={null}><RoomList /></Suspense>;
}
