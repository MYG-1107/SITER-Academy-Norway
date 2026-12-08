(() => {
  "use strict";
  const MANIFEST_URL = "/locales/route-manifest.json";
  const path = window.location.pathname.replace(/index\\.html$/, "").replace(/\\/{2,}/g, "/") || "/";
  const isEjite = path === "/ejite" || path.startsWith("/ejite/");
  const scope = isEjite ? "ejite" : "site";
  const match = isEjite ? path.match(/^\\/ejite\\/([a-z]{2})(?:\\/(.*))?$/) : path.match(/^\\/([a-z]{2})(?:\\/(.*))?$/);
  const prefixedLanguage = match ? match[1] : null;
  const currentLanguage = prefixedLanguage || "en";
  const relativePath = match ? (match[2] ? "/" + match[2].replace(/\\/$/, "") + "/" : "/") : (isEjite ? (path.replace(/^\\/ejite/, "") || "/") : path);
  const storageKey = isEjite ? "siteracademy.ejite.language" : "siteracademy.language";

  const rewriteLinks = () => {
    if (!prefixedLanguage || currentLanguage !== "en") return;
    document.querySelectorAll('a[href^="/"]').forEach((anchor) => {
      const href = anchor.getAttribute("href") || "";
      if (!href || href.startsWith("/assets/") || href.startsWith("/SITER") ||
          href.startsWith("/ejite/ejite-") || href.startsWith("/feed") ||
          href.startsWith("/sitemap.xml") || href.startsWith("/robots.txt") ||
          href.startsWith("/locales/") || href.startsWith("/en/") ||
          href.startsWith("/ejite/en/")) return;
      if (scope === "ejite") {
        if (href === "/") anchor.setAttribute("href", "/en/");
        else if (href === "/ejite" || href === "/ejite/") anchor.setAttribute("href", "/ejite/en/");
        else if (href.startsWith("/ejite/")) anchor.setAttribute("href", "/ejite/en/" + href.slice(7).replace(/^\\//, ""));
        else anchor.setAttribute("href", "/en" + href);
      } else {
        if (href === "/ejite" || href === "/ejite/") anchor.setAttribute("href", "/ejite/en/");
        else if (href.startsWith("/ejite/")) anchor.setAttribute("href", "/ejite/en/" + href.slice(7).replace(/^\\//, ""));
        else anchor.setAttribute("href", "/en" + href);
      }
    });
  };

  const buildSwitcher = (manifest) => {
    const nav = document.querySelector(scope === "ejite" ? ".ejite-nav" : ".site-nav");
    if (!nav || nav.querySelector(".locale-switcher")) return;
    const wrap = document.createElement("div");
    wrap.className = "locale-switcher";
    const label = document.createElement("label");
    label.className = "sr-only";
    label.htmlFor = scope === "ejite" ? "ejite-language" : "site-language";
    label.textContent = currentLanguage === "ar" ? "اللغة" : "Language";
    const select = document.createElement("select");
    select.id = label.htmlFor;
    select.setAttribute("aria-label", label.textContent);
    (manifest.languages || []).forEach((language) => {
      const option = document.createElement("option");
      option.value = language.code;
      option.textContent = language.code.toUpperCase() + " · " + language.native;
      option.selected = language.code === currentLanguage;
      select.appendChild(option);
    });
    select.addEventListener("change", () => {
      const next = select.value;
      try { localStorage.setItem(storageKey, next); } catch (_) {}
      const available = (manifest[scope] && manifest[scope][next]) || ["/"];
      const relative = relativePath.endsWith("/") ? relativePath : relativePath + "/";
      const destination = available.includes(relative) ? relative : "/";
      const url = scope === "ejite"
        ? "/ejite/" + next + (destination === "/" ? "/" : destination)
        : "/" + next + (destination === "/" ? "/" : destination);
      window.location.assign(url.replace(/\\/{2,}/g, "/"));
    });
    wrap.append(label, select);
    nav.appendChild(wrap);
  };

  const applyDocumentLanguage = (manifest) => {
    const language = (manifest.languages || []).find(x => x.code === currentLanguage) || {};
    document.documentElement.lang = currentLanguage === "no" ? "nb" : currentLanguage;
    document.documentElement.dir = language.dir || "ltr";
    try { localStorage.setItem(storageKey, currentLanguage); } catch (_) {}
  };

  fetch(MANIFEST_URL, { credentials: "same-origin" })
    .then((r) => { if (!r.ok) throw new Error("Locale manifest unavailable"); return r.json(); })
    .then((manifest) => {
      window.SITER_LOCALE_MANIFEST = manifest;
      applyDocumentLanguage(manifest);
      rewriteLinks();
      buildSwitcher(manifest);
    })
    .catch(() => {
      document.documentElement.lang = currentLanguage === "no" ? "nb" : currentLanguage;
      document.documentElement.dir = currentLanguage === "ar" ? "rtl" : "ltr";
    });

  const preferred = (() => { try { return localStorage.getItem(storageKey); } catch (_) { return null; } })();
  if (!prefixedLanguage && preferred && preferred !== "en" && (path === "/" || path === "/ejite/")) {
    window.location.replace(isEjite ? "/ejite/" + preferred + "/" : "/" + preferred + "/");
  }
})();