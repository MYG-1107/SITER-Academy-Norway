(() => {
  const toggle = document.querySelector(".ejite-menu-toggle");
  const nav = document.querySelector(".ejite-nav");
  if (toggle && nav) {
    const closeMenu = () => {
      nav.classList.remove("is-open");
      toggle.setAttribute("aria-expanded","false");
      toggle.textContent = "Menu";
    };
    toggle.addEventListener("click", () => {
      const open = !nav.classList.contains("is-open");
      nav.classList.toggle("is-open",open);
      toggle.setAttribute("aria-expanded",String(open));
      toggle.textContent = open ? "Close" : "Menu";
    });
    nav.querySelectorAll("a").forEach((link) => link.addEventListener("click",closeMenu));
    document.addEventListener("keydown",(event)=>{if(event.key==="Escape")closeMenu();});
  }
  const path = window.location.pathname.replace(/index\.html$/,"").replace(/\/{2,}/g,"/");
  document.querySelectorAll(".ejite-nav a[data-path]").forEach((link)=>{
    if(link.dataset.path===path) link.setAttribute("aria-current","page");
  });
  const translate = document.querySelector(".ejite-translate");
  if(translate) translate.href = "https://translate.google.com/translate?sl=auto&tl=no&u="+encodeURIComponent(window.location.href);
  document.querySelectorAll("[data-ejite-year]").forEach((node)=>node.textContent=String(new Date().getFullYear()));
})();