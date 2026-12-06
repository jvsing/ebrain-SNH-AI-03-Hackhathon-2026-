type Theme = "light" | "dark";

export function initializeTheme() {
  let theme: Theme = "light";
  try {
    if (localStorage.getItem("ebrain-theme") === "dark") theme = "dark";
  } catch {
    // Storage may be unavailable in this browser.
  }
  document.documentElement.dataset.theme = theme;
}

export function currentTheme(): Theme {
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

export function setTheme(theme: Theme) {
  document.documentElement.dataset.theme = theme;
  try {
    localStorage.setItem("ebrain-theme", theme);
  } catch {
    // The preference still applies to the current page.
  }
}
