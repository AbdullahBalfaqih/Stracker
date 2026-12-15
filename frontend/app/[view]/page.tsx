import { notFound } from "next/navigation";
const views = ["watchlist", "alerts", "sources"];
export function generateStaticParams() {
  return views.map((view) => ({ view }));
}
export default async function View({
  params,
}: {
  params: Promise<{ view: string }>;
}) {
  const { view } = await params;
  if (!views.includes(view)) notFound();
  return null;
}
