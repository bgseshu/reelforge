// Tiny hash router (works the same in the desktop app, the PWA and file:// builds).
import { useEffect, useState } from "react";

export type Route =
  | { name: "create" }
  | { name: "library" }
  | { name: "project"; id: string }
  | { name: "settings" }
  | { name: "help" };

export function parse(hash: string): Route {
  const h = hash.replace(/^#\/?/, "");
  const [a, b] = h.split("/");
  if (a === "library") return { name: "library" };
  if (a === "project" && b) return { name: "project", id: b };
  if (a === "settings") return { name: "settings" };
  if (a === "help") return { name: "help" };
  return { name: "create" };
}

export function go(path: string) { location.hash = "#/" + path.replace(/^\//, ""); }

export function useRoute(): Route {
  const [route, setRoute] = useState(() => parse(location.hash));
  useEffect(() => {
    const on = () => { setRoute(parse(location.hash)); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return route;
}
