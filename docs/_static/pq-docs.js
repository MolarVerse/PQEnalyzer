// Furo keeps its theme on <body>; the PQ tokens read it from <html>.
const syncTheme = () => {
  const theme = document.body.dataset.theme;
  if (theme === "light" || theme === "dark") {
    document.documentElement.dataset.theme = theme;
  } else {
    delete document.documentElement.dataset.theme;
  }
};

const linkFigures = () => {
  for (const image of document.querySelectorAll("article img")) {
    if (image.closest("a, button")) continue;
    const link = document.createElement("a");
    link.href = image.currentSrc || image.src;
    link.className = "pq-figure-link";
    for (const name of ["only-light", "only-dark"]) {
      if (image.classList.contains(name)) link.classList.add(name);
    }
    link.setAttribute("aria-label", `Open figure at full size: ${image.alt}`);
    image.before(link);
    link.append(image);
  }
};

const start = () => {
  syncTheme();
  new MutationObserver(syncTheme).observe(document.body, {
    attributes: true,
    attributeFilter: ["data-theme"],
  });
  linkFigures();
};

if (document.body) syncTheme();
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", start);
} else {
  start();
}
