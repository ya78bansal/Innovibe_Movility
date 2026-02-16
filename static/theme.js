function toggleTheme() {
  const html = document.documentElement;
  const theme = html.getAttribute("data-theme");
  const newTheme = theme === "dark" ? "light" : "dark";
  html.setAttribute("data-theme", newTheme);
  localStorage.setItem("theme", newTheme);
}

(function () {
  const saved = localStorage.getItem("theme");
  if (saved) {
    document.documentElement.setAttribute("data-theme", saved);
  }
})();
