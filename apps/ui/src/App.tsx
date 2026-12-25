import { useEffect, useState } from "react";
import { HelpCircle, Library as LibIcon, PlusCircle, Settings as Cog, WifiOff } from "lucide-react";
import { api, consumePairingLink, getServer, runningInDesktopApp } from "./api";
import { go, useRoute } from "./router";
import Create from "./pages/Create";
import Library from "./pages/Library";
import ProjectPage from "./pages/ProjectPage";
import Settings from "./pages/Settings";
import Help from "./pages/Help";
import InstallPrompt from "./components/InstallPrompt";
import { Notice, useOnline } from "./components/ui";

const NAV = [
  { name: "create", path: "", label: "Create", Icon: PlusCircle },
  { name: "library", path: "library", label: "Library", Icon: LibIcon },
  { name: "settings", path: "settings", label: "Settings", Icon: Cog },
  { name: "help", path: "help", label: "Help", Icon: HelpCircle },
] as const;

export default function App() {
  const route = useRoute();
  const online = useOnline();
  const [paired] = useState(() => consumePairingLink());
  const [engine, setEngine] = useState<"checking" | "ok" | "down" | "none">(getServer() ? "checking" : "none");

  useEffect(() => {
    if (!getServer()) return;
    let tries = 0;
    const ping = () => api.health().then(() => setEngine("ok")).catch(() => {
      // the desktop engine needs a few seconds to start the first time
      if (runningInDesktopApp && tries++ < 60) setTimeout(ping, 1000); else setEngine("down");
    });
    ping();
  }, [route.name]);

  useEffect(() => { if (engine === "none" && route.name === "create") go("settings"); }, [engine, route.name]);
  useEffect(() => {
    if ("Notification" in window && Notification.permission === "default" && engine === "ok") {
      const ask = () => { Notification.requestPermission(); window.removeEventListener("click", ask); };
      window.addEventListener("click", ask, { once: true });
    }
  }, [engine]);

  const active = route.name === "project" ? "library" : route.name;

  return (
    <div className="min-h-full md:flex">
      <aside className="hidden md:flex md:w-60 md:flex-col md:fixed md:inset-y-0 border-r border-ink-800 bg-ink-900/60 p-4 gap-1">
        <div className="flex items-center gap-2 px-2 py-3 mb-2">
          <img src="/icon.svg" alt="" className="size-8" />
          <span className="text-lg font-bold">ReelForge</span>
        </div>
        {NAV.map(({ name, path, label, Icon }) => (
          <a key={name} href={`#/${path}`} className={`flex items-center gap-3 rounded-xl px-3 py-2.5 font-medium transition ${active === name ? "bg-brand-500/15 text-brand-400" : "text-slate-300 hover:bg-ink-800"}`}>
            <Icon size={19} /> {label}
          </a>
        ))}
        <div className="mt-auto text-xs text-slate-500 px-2">Free · open-source AI</div>
      </aside>

      <main className="md:ml-60 flex-1 safe-top">
        <div className="mx-auto max-w-3xl px-4 pt-5 pb-28 md:pb-10 space-y-4">
          {!online && <Notice kind="warn"><WifiOff size={15} className="inline -mt-0.5" /> You're offline. Making videos needs an internet connection.</Notice>}
          {engine === "checking" && runningInDesktopApp && (
            <Notice kind="info">Starting the video engine… The very first start after installing can take up to a minute.</Notice>
          )}
          {paired && <Notice kind="ok">Phone connected to your ReelForge server. You're ready to go!</Notice>}
          {engine === "down" && route.name !== "settings" && (
            <Notice kind="error">
              {runningInDesktopApp ? "The video engine didn't start. Please restart ReelForge." : "Can't reach your ReelForge server."}{" "}
              <a className="underline" href="#/settings">Check Settings</a>
            </Notice>
          )}
          {engine === "none" && route.name !== "settings" && route.name !== "help" && (
            <Notice kind="info">First, connect to your ReelForge server in <a className="underline" href="#/settings">Settings</a>.</Notice>
          )}
          <InstallPrompt />
          {route.name === "create" && <Create />}
          {route.name === "library" && <Library />}
          {route.name === "project" && <ProjectPage id={route.id} key={route.id} />}
          {route.name === "settings" && <Settings />}
          {route.name === "help" && <Help />}
        </div>
      </main>

      <nav className="md:hidden fixed bottom-0 inset-x-0 z-20 border-t border-ink-800 bg-ink-900/95 backdrop-blur safe-bottom">
        <div className="grid grid-cols-4">
          {NAV.map(({ name, path, label, Icon }) => (
            <a key={name} href={`#/${path}`} className={`flex flex-col items-center gap-0.5 py-2.5 text-[11px] font-medium ${active === name ? "text-brand-400" : "text-slate-400"}`}>
              <Icon size={22} /> {label}
            </a>
          ))}
        </div>
      </nav>
    </div>
  );
}
