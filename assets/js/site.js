(() => {
  const TITLE_LOGO = "/SITER%20Academy%20Norway%20-Title%20logo.png";
  const currentPath = window.location.pathname.replace(/index\.html$/, "").replace(/\/{2,}/g, "/") || "/";

  // Use the compact SITER mark in every browser tab and touch shortcut.
  const setIcon = (rel, type) => {
    let link = document.querySelector('link[rel~="' + rel + '"]');
    if (!link) {
      link = document.createElement("link");
      link.rel = rel;
      if (type) link.type = type;
      document.head.appendChild(link);
    }
    link.href = TITLE_LOGO;
  };
  setIcon("icon", "image/png");
  setIcon("apple-touch-icon");
  const themeColor = document.querySelector('meta[name="theme-color"]');
  if (themeColor) themeColor.content = "#373b91";

  // Keep only the mark in the header; retain the full name and tagline in the footer.
  document.querySelectorAll(".site-header .brand-name, .site-header .brand-sub").forEach((node) => node.remove());
  document.querySelectorAll(".site-header .brand-mark, .footer-brand .brand-mark").forEach((img) => {
    img.src = TITLE_LOGO;
    img.alt = "SITER Academy Norway logo";
    img.decoding = "async";
  });

  // A lightweight branded loading cover remains visible while the page's assets load.
  const loader = document.createElement("div");
  loader.className = "site-loader";
  loader.setAttribute("role", "status");
  loader.setAttribute("aria-live", "polite");
  loader.innerHTML = '<div class="site-loader-inner"><img src="' + TITLE_LOGO + '" alt="SITER Academy Norway"><span class="site-loader-ring" aria-hidden="true"></span><span class="site-loader-text">Loading SITER Academy Norway</span><span class="sr-only">Please wait while the page loads.</span></div>';
  if (document.body) document.body.prepend(loader);
  const finishLoading = () => {
    loader.classList.add("is-hidden");
    window.setTimeout(() => loader.remove(), 350);
  };
  if (document.readyState === "complete") {
    finishLoading();
  } else {
    window.addEventListener("load", finishLoading, { once: true });
    window.addEventListener("pageshow", finishLoading, { once: true });
    // A broken third-party resource should never leave the page covered indefinitely.
    window.setTimeout(finishLoading, 15000);
  }

  // Restore the wider SITER site structure in a compact, keyboard-accessible navigation.
  const nav = document.querySelector(".site-nav");
  if (nav) {
    const groups = [
      { type: "link", label: "Home", href: "/" },
      { type: "link", label: "About", href: "/about/" },
      { type: "menu", label: "Learning", links: [
        ["All programmes", "/courses/"], ["AI Engineering", "/ai-engineer/"],
        ["Data Engineering", "/data-engineer/"], ["Full Stack + Cloud", "/full-stack-development-cloud-engineering/"],
        ["Microsoft Curriculum", "/microsoft-curriculum/"], ["Microsoft Certifications", "/microsoft-certifications/"],
        ["Cisco & Cybersecurity", "/cisco-courses/"], ["Training Labs", "/training-labs/"],
        ["Bootcamps", "/bootcamps/"]
      ]},
      { type: "menu", label: "Learner Services", links: [
        ["All learner services", "/services/"], ["SITER Talent Pool", "/talent-pool/"],
        ["Career Guidance", "/career-guidance/"], ["e-Map", "/emap/"],
        ["e-Learning Portal", "/e-learning/"], ["Admissions", "/admissions/"],
        ["Success Manager", "/success-manager/"], ["Language Studies", "/language-studies/"]
      ]},
      { type: "menu", label: "Research & Events", links: [
        ["Research & Development", "/research/"], ["EJITE Journal", "/ejite-journal/"],
        ["Research Consortium", "/research-consortium/"], ["Norway Conference", "/norway-conference/"],
        ["Conferences & Events", "/conferences/"], ["Faculty Development", "/faculty-development-programmes/"]
      ]},
      { type: "link", label: "Insights", href: "/insights/" },
      { type: "link", label: "Contact", href: "/contact/" }
    ];
    const isCurrent = (href) => href === "/" ? currentPath === "/" : currentPath === href || currentPath.startsWith(href);
    const linkMarkup = (label, href) => '<a href="' + href + '"' + (isCurrent(href) ? ' aria-current="page"' : "") + '>' + label + '</a>';
    nav.innerHTML = groups.map((group, index) => {
      if (group.type === "link") return linkMarkup(group.label, group.href);
      const open = group.links.some(([,href]) => isCurrent(href));
      return '<details class="nav-dropdown' + (open ? ' is-current' : '') + '"' + (open ? ' open' : '') + '><summary>' + group.label + '</summary><div class="dropdown-menu">' + group.links.map(([label,href]) => linkMarkup(label,href)).join("") + '</div></details>';
    }).join("");
    nav.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        nav.classList.remove("is-open");
        nav.querySelectorAll("details[open]").forEach((item) => item.removeAttribute("open"));
        const toggle = document.querySelector(".menu-toggle");
        if (toggle) toggle.setAttribute("aria-expanded", "false");
      });
    });
  }

  const toggle = document.querySelector(".menu-toggle");
  const closeMenu = () => {
    if (!nav || !toggle) return;
    nav.classList.remove("is-open");
    toggle.setAttribute("aria-expanded", "false");
    toggle.setAttribute("aria-label", "Open navigation menu");
    toggle.textContent = "☰";
  };
  if (toggle && nav) {
    toggle.addEventListener("click", () => {
      const willOpen = !nav.classList.contains("is-open");
      nav.classList.toggle("is-open", willOpen);
      toggle.setAttribute("aria-expanded", String(willOpen));
      toggle.setAttribute("aria-label", willOpen ? "Close navigation menu" : "Open navigation menu");
      toggle.textContent = willOpen ? "×" : "☰";
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        closeMenu();
        nav.querySelectorAll("details[open]").forEach((item) => item.removeAttribute("open"));
      }
    });
    document.addEventListener("click", (event) => {
      if (!nav.contains(event.target) && !toggle.contains(event.target)) {
        nav.querySelectorAll("details[open]").forEach((item) => item.removeAttribute("open"));
      }
    });
    window.addEventListener("resize", () => {
      if (window.innerWidth > 900) closeMenu();
    });
  }

  document.querySelectorAll("[data-year]").forEach((node) => {
    node.textContent = String(new Date().getFullYear());
  });
})();