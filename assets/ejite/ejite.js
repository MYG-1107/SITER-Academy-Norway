(() => {
  const toggle = document.querySelector(".ejite-menu-toggle");
  const nav = document.querySelector(".ejite-nav");
  if (toggle && nav) {
    toggle.addEventListener("click", () => {
      const open = !nav.classList.contains("is-open");
      nav.classList.toggle("is-open", open);
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "Close journal navigation" : "Open journal navigation");
      toggle.textContent = open ? "Close" : "Menu";
    });
    nav.querySelectorAll("a").forEach((link) => link.addEventListener("click", () => {
      nav.classList.remove("is-open");
      toggle.setAttribute("aria-expanded", "false");
      toggle.textContent = "Menu";
    }));
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        nav.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
        toggle.textContent = "Menu";
      }
    });
  }
  const path = window.location.pathname.replace(/index\.html$/, "").replace(/\/{2,}/g, "/");
  document.querySelectorAll(".ejite-nav a").forEach((link) => {
    const href = new URL(link.href, window.location.origin).pathname;
    if (href === path || (href !== "/ejite/" && path.startsWith(href))) link.setAttribute("aria-current", "page");
  });
  document.querySelectorAll("[data-ejite-year]").forEach((node) => node.textContent = String(new Date().getFullYear()));
})();