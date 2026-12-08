(() => {
  "use strict";
  const LANGUAGES = [["en","English"],["no","Norsk (bokmål)"],["sv","Svenska"],["da","Dansk"],["fi","Suomi"],["de","Deutsch"],["fr","Français"],["es","Español"],["it","Italiano"],["pt","Português"],["nl","Nederlands"],["pl","Polski"],["uk","Українська"],["el","Ελληνικά"],["cs","Čeština"],["ro","Română"],["hu","Magyar"],["ar","العربية"],["hi","हिन्दी"],["ja","日本語"],["ko","한국어"],["zh","简体中文"]];
  const CODES = new Set(LANGUAGES.map(([code]) => code));
  const SITE_ROUTES = Object.fromEntries(LANGUAGES.map(([code]) => [code, code === "en" ? ["*"] : ["/","/about/","/courses/","/contact/"]]));
  const EJITE_ROUTES = Object.fromEntries(LANGUAGES.map(([code]) => [code, code === "en" ? ["*"] : ["/","/about/","/aims-scope/","/call-for-papers/","/submission-guidelines/","/peer-review/","/contact/"]]));
  const normalise = (value) => {
    let path = (value || "/").replace(/index\.html$/i, "");
    if (!path.startsWith("/")) path = "/" + path;
    path = path.replace(/\/{2,}/g, "/");
    if (!path.endsWith("/")) path += "/";
    return path || "/";
  };
  const rawPath = normalise(window.location.pathname);
  const isEjite = rawPath === "/ejite/" || rawPath.startsWith("/ejite/");
  let currentCode = null;
  let pagePath = rawPath;
  if (isEjite) {
    const remainder = rawPath.slice("/ejite/".length);
    const match = remainder.match(/^([a-z]{2})(\/.*)?$/i);
    if (match && CODES.has(match[1].toLowerCase())) {
      currentCode = match[1].toLowerCase();
      pagePath = normalise(match[2] || "/");
    } else pagePath = normalise("/" + remainder);
  } else {
    const match = rawPath.match(/^\/([a-z]{2})(\/.*)?$/i);
    if (match && CODES.has(match[1].toLowerCase())) {
      currentCode = match[1].toLowerCase();
      pagePath = normalise(match[2] || "/");
    }
  }
  const routes = isEjite ? EJITE_ROUTES : SITE_ROUTES;
  const routeExists = (code, path) => {
    const list = routes[code] || [];
    return list.includes("*") || list.includes(path);
  };
  const routeFor = (code, path) => {
    const selectedPath = routeExists(code, path) ? path : "/";
    return isEjite
      ? "/ejite/" + code + (selectedPath === "/" ? "/" : selectedPath)
      : "/" + code + (selectedPath === "/" ? "/" : selectedPath);
  };
  let preferred = "en";
  try {
    const saved = window.localStorage.getItem("siter-language");
    if (saved && CODES.has(saved)) preferred = saved;
  } catch (_) {}
  if (!currentCode) {
    const target = routeFor(preferred, pagePath);
    if (target !== rawPath) {
      window.location.replace(target);
      return;
    }
    currentCode = preferred;
  } else if (!routeExists(currentCode, pagePath)) {
    window.location.replace(routeFor(currentCode, "/"));
    return;
  }
  const locale = LANGUAGES.find(([code]) => code === currentCode);
  const direction = currentCode === "ar" ? "rtl" : "ltr";
  document.documentElement.lang = currentCode;
  document.documentElement.dir = direction;
  document.documentElement.setAttribute("data-language", currentCode);
  const nav = document.querySelector(".site-nav, .ejite-nav");
  if (nav && !document.getElementById("site-language-switcher")) {
    document.querySelectorAll(".ejite-translate").forEach((node) => node.remove());
    const label = document.createElement("label");
    label.className = "site-language-control";
    label.setAttribute("for", "site-language-switcher");
    const hidden = document.createElement("span");
    hidden.className = "site-language-label";
    hidden.textContent = currentCode === "ar" ? "اللغة" : currentCode === "hi" ? "भाषा" : "Language";
    const select = document.createElement("select");
    select.id = "site-language-switcher";
    select.name = "language";
    select.setAttribute("aria-label", hidden.textContent);
    LANGUAGES.forEach(([code, name]) => {
      const option = document.createElement("option");
      option.value = code;
      option.textContent = code.toUpperCase() + " — " + name;
      option.selected = code === currentCode;
      select.appendChild(option);
    });
    select.addEventListener("change", () => {
      const selected = select.value;
      try { window.localStorage.setItem("siter-language", selected); } catch (_) {}
      window.location.assign(routeFor(selected, pagePath));
    });
    label.append(hidden, select);
    nav.appendChild(label);
  }
})();