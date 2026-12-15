// Memory-only navigation for the downloadable, opaque-origin demo preview.
// The actual application uses Next.js App Router, not this adapter.
import { useSyncExternalStore } from "react";
let current = "/";
const listeners = new Set<() => void>();
const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
};
export function usePathname() {
  return useSyncExternalStore(
    subscribe,
    () => current,
    () => "/",
  );
}
export function useRouter() {
  return {
    push(path: string) {
      current = path;
      listeners.forEach((fn) => fn());
    },
  };
}
