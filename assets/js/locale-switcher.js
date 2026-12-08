(() => {
  "use strict";
  const MANIFEST_URL = "/locales/route-manifest.json";
  const path = window.location.pathname.replace(/index[.]html$/, "").replace(/[/]{2,}/g, "/") || "/";
  const isEjite = path === "/ejite" || path.startsWith("/ejite/");
  const scope = isEjite ? "ejite" : "site";
  const match = isEjite
    ? path.match(/^\/ejite\/([a-z]{2})(?:\/(.*))?$/)
    : path.match(/^\/([a-z]{2})(?:\/(.*))?$/);
  const prefixedLanguage = match ? match[1] : null;
  const currentLanguage = prefixedLanguage || "en";
  const relativePath = match
    ? (match[2] ? "/" + match[2].replace(/\/$/, "") + "/" : "/")
    : (isEjite ? (path.slice("/ejite".length) || "/") : path);
  const storageKey = "siteracademynorge.language";

  const readPreferred = () => {
    try { return localStorage.getItem(storageKey); } catch (_) { return null; }
  };
  const savePreferred = (language) => {
    try { localStorage.setItem(storageKey, language); } catch (_) {}
  };

  const getTarget = (manifest, language) => {
    const available = (manifest[scope] && manifest[scope][language]) || ["/"];
    const route = relativePath.endsWith("/") ? relativePath : relativePath + "/";
    const destination = available.includes(route) ? route : "/";
    const target = scope === "ejite"
      ? "/ejite/" + language + (destination === "/" ? "/" : destination)
      : "/" + language + (destination === "/" ? "/" : destination);
    return target.replace(/\/{2,}/g, "/");
  };

  const buildSwitcher = (manifest) => {
    const nav = document.querySelector(scope === "ejite" ? ".ejite-nav" : ".site-nav");
    if (!nav || nav.querySelector(".locale-switcher")) return;

    const languages = manifest.languages || [];
    const current = languages.find((language) => language.code === currentLanguage) || {};
    const wrap = document.createElement("div");
    wrap.className = "locale-switcher";

    const trigger = document.createElement("button");
    trigger.className = "locale-trigger";
    trigger.type = "button";
    trigger.setAttribute("aria-label", currentLanguage === "ar" ? "اختر اللغة" : "Select language");
    trigger.setAttribute("aria-haspopup", "menu");
    trigger.setAttribute("aria-expanded", "false");
    trigger.setAttribute("aria-controls", "site-language-menu");
    trigger.title = current.native || current.name || "Language";
    trigger.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
      + '<circle cx="12" cy="12" r="9.2"></circle>'
      + '<path d="M2.9 12h18.2M12 2.8c2.3 2.5 3.4 5.6 3.4 9.2s-1.1 6.7-3.4 9.2c-2.3-2.5-3.4-5.6-3.4-9.2s1.1-6.7 3.4-9.2Z"></path>'
      + '</svg>';

    const menu = document.createElement("div");
    menu.className = "locale-menu";
    menu.id = "site-language-menu";
    menu.setAttribute("role", "menu");
    menu.setAttribute("aria-label", currentLanguage === "ar" ? "اختر اللغة" : "Choose a language");
    menu.hidden = true;

    languages.forEach((language) => {
      const choice = document.createElement("button");
      choice.className = "locale-choice";
      choice.type = "button";
      choice.setAttribute("role", "menuitem");
      choice.dataset.language = language.code;
      choice.setAttribute("aria-current", language.code === currentLanguage ? "true" : "false");

      const code = document.createElement("span");
      code.className = "locale-code";
      code.textContent = language.code.toUpperCase();

      const name = document.createElement("span");
      name.className = "locale-name";
      name.textContent = language.native || language.name || language.code;

      const mark = document.createElement("span");
      mark.className = "locale-current-mark";
      mark.setAttribute("aria-hidden", "true");
      mark.textContent = language.code === currentLanguage ? "✓" : "";

      choice.append(code, name, mark);
      choice.addEventListener("click", () => {
        savePreferred(language.code);
        window.location.assign(getTarget(manifest, language.code));
      });
      menu.appendChild(choice);
    });

    const closeMenu = (restoreFocus = false) => {
      menu.hidden = true;
      wrap.classList.remove("is-open");
      trigger.setAttribute("aria-expanded", "false");
      if (restoreFocus) trigger.focus();
    };

    trigger.addEventListener("click", () => {
      const open = menu.hidden;
      menu.hidden = !open;
      wrap.classList.toggle("is-open", open);
      trigger.setAttribute("aria-expanded", String(open));
      if (open) {
        const selected = menu.querySelector('[aria-current="true"]');
        if (selected) selected.focus();
      }
    });

    menu.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        closeMenu(true);
      }
    });
    document.addEventListener("click", (event) => {
      if (!wrap.contains(event.target)) closeMenu(false);
    });

    wrap.append(trigger, menu);
    nav.appendChild(wrap);
  };

  const applyDocumentLanguage = (manifest) => {
    const language = (manifest.languages || []).find((item) => item.code === currentLanguage) || {};
    document.documentElement.lang = currentLanguage;
    document.documentElement.dir = language.dir || (currentLanguage === "ar" ? "rtl" : "ltr");
    if (prefixedLanguage) savePreferred(currentLanguage);
  };

  fetch(MANIFEST_URL, { credentials: "same-origin" })
    .then((response) => {
      if (!response.ok) throw new Error("Locale route manifest unavailable");
      return response.json();
    })
    .then((manifest) => {
      window.SITER_LOCALE_MANIFEST = manifest;
      const preferred = readPreferred() || "en";
      if (!prefixedLanguage) {
        window.location.replace(getTarget(manifest, preferred));
        return;
      }
      applyDocumentLanguage(manifest);
      buildSwitcher(manifest);
    })
    .catch(() => {
      document.documentElement.lang = currentLanguage;
      document.documentElement.dir = currentLanguage === "ar" ? "rtl" : "ltr";
    });
})();