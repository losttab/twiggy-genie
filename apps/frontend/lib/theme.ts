export type Theme = "system" | "light" | "dark";
export const themeKey = "twiggy-theme";

export function themePreference(value: string | null): Theme {
  return value === "light" || value === "dark" ? value : "system";
}

export function resolveTheme(preference: Theme, systemDark: boolean) {
  return preference === "system" ? (systemDark ? "dark" : "light") : preference;
}

// Static script in the document head applies the same preference before first paint.
export const themeBoot = `(()=>{let p="system";try{const v=localStorage.getItem("${themeKey}");if(v==="light"||v==="dark")p=v}catch{}document.documentElement.dataset.theme=p==="system"?(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"):p;document.documentElement.dataset.themePreference=p})()`;
