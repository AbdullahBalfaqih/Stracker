"use client";
import dynamic from "next/dynamic";
import { MotionConfig } from "framer-motion";
// The wallet/localStorage workspace mounts once, in the persistent App Router layout.
// Server pages own URLs; route changes do not discard the in-memory auth session.
const Dashboard = dynamic(() => import("../src/App"), {
  ssr: false,
  loading: () => (
    <div className="workspace-loading" role="status">
      Loading ParityLens…
    </div>
  ),
});
export default function Workspace() {
  return (
    <MotionConfig reducedMotion="user">
      <Dashboard />
    </MotionConfig>
  );
}
