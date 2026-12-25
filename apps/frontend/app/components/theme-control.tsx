"use client";

import { useEffect, useState } from "react";
import { resolveTheme, themeKey, themePreference, type Theme } from "../../lib/theme";

export function ThemeControl() {
  const [preference, setPreference] = useState<Theme>("system");
  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => {
      const root = document.documentElement;
      const value = themePreference(root.dataset.themePreference ?? null);
      root.dataset.theme = resolveTheme(value, media.matches);
      setPreference(value);
    };
    const sync = (event: StorageEvent) => {
      if (event.key !== themeKey && event.key !== null) return;
      document.documentElement.dataset.themePreference = themePreference(event.newValue);
      apply();
    };
    apply();
    media.addEventListener("change", apply);
    window.addEventListener("storage", sync);
    return () => {
      media.removeEventListener("change", apply);
      window.removeEventListener("storage", sync);
    };
  }, []);

  return <label className="theme-control" title="Choose appearance">
    <span aria-hidden="true">&#9680;</span>
    <span className="sr-only">Appearance</span>
    <select value={preference} onChange={event => {
      const value = themePreference(event.target.value);
      document.documentElement.dataset.themePreference = value;
      document.documentElement.dataset.theme = resolveTheme(value, window.matchMedia("(prefers-color-scheme: dark)").matches);
      try { window.localStorage.setItem(themeKey, value); } catch { /* Preference remains active for this page. */ }
      setPreference(value);
    }}>
      <option value="system">System</option>
      <option value="light">Light</option>
      <option value="dark">Dark</option>
    </select>
  </label>;
}
