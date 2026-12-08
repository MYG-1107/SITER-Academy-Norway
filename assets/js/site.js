(() => {
  const toggle = document.querySelector(".menu-toggle");
  const nav = document.querySelector(".site-nav");

  const currentPath = window.location.pathname
    .replace(/index\.html$/, "")
    .replace(/\/{2,}/g, "/") || "/";

  const isCurrent = (href) => href === "/"
    ? currentPath === "/"
    : currentPath === href || currentPath.startsWith(href);

  // Navigation labels follow the new SITER Academy structure while all
  // existing programme, service, event and article URLs remain unchanged.
  const groups = [
    { type: "link", label: "Home", href: "/" },
    { type: "menu", label: "Programs", links: [
      ["All Programs", "/courses/"],
      ["AI Engineer", "/ai-engineer/"],
      ["Data Engineer", "/data-engineer/"],
      ["AI & Data Engineer", "/ai-data-engineer/"],
      ["Full Stack Development", "/full-stack-development/"],
      ["Full Stack & Cloud Engineering", "/full-stack-development-cloud-engineering/"],
      ["Microsoft Certifications", "/microsoft-certifications/"],
      ["Microsoft Azure", "/microsoft-azure/"],
      ["Cisco Networking Courses", "/cisco-courses/"],
      ["Training Labs", "/training-labs/"],
      ["Short Programs & Bootcamps", "/2-month-programs/"],
      ["Language Studies", "/language-studies/"]
    ]},
    { type: "menu", label: "Events", links: [
      ["Conferences & Events", "/conferences/"],
      ["Norway Conference", "/norway-conference/"],
      ["Faculty Development Programs", "/faculty-development-programmes/"],
      ["Research Consortium", "/research-consortium/"],
      ["EJITE Journal", "/ejite-journal/"],
      ["PaperChair Peer Review", "/paperchair-peer-review/"]
    ]},
    { type: "menu", label: "Services", links: [
      ["Admissions", "/admissions/"],
      ["Career Guidance", "/career-guidance/"],
      ["Career Opportunities", "/career-opportunities/"],
      ["Latest Jobs", "/latest-jobs/"],
      ["SITER Talent Pool", "/talent-pool/"],
      ["e-Map", "/emap/"],
      ["e-Learning Portal", "/e-learning/"],
      ["Success Manager", "/success-manager/"],
      ["FAQs", "/faq/"]
    ]},
    { type: "menu", label: "About", links: [
      ["About SITER Academy", "/about/"],
      ["B2B Collaboration", "/collaboration/"],
      ["Academic Collaboration", "/academic-collaboration/"],
      ["Research & Development", "/research/"]
    ]},
    { type: "menu", label: "News & Blogs", links: [
      ["Insights & Resources", "/insights/"],
      ["Technical Articles", "/category/technical-blogs/"],
      ["Professional Development Articles", "/category/non-technical-blogs/"],
      ["AI Engineer vs Data Engineer", "/insights/ai-engineer-vs-data-engineer/"],
      ["Building a Cloud Portfolio", "/insights/building-a-cloud-portfolio/"],
      ["Full Stack Developer Roadmap", "/insights/full-stack-developer-roadmap/"],
      ["Certification Study Plan", "/insights/certification-study-plan/"],
      ["Research Integrity", "/insights/research-integrity/"],
      ["Technology Career CV Guide", "/insights/technology-career-cv/"]
    ]},
    { type: "link", label: "Contact", href: "/contact/" }
  ];

  if (nav) {
    const linkMarkup = (label, href) =>
      '<a href="' + href + '"' + (isCurrent(href) ? ' aria-current="page"' : "") + '>' + label + '</a>';

    nav.innerHTML = groups.map((group) => {
      if (group.type === "link") return linkMarkup(group.label, group.href);
      const expanded = group.links.some(([, href]) => isCurrent(href));
      return '<details class="nav-dropdown"' + (expanded ? ' open' : '') + '>' +
        '<summary>' + group.label + '</summary>' +
        '<div class="dropdown-menu">' +
        group.links.map(([label, href]) => linkMarkup(label, href)).join("") +
        '</div></details>';
    }).join("");

    const dropdowns = Array.from(nav.querySelectorAll(".nav-dropdown"));
    const closeOtherDropdowns = (keep = null) => {
      dropdowns.forEach((item) => {
        if (item !== keep) item.open = false;
      });
    };
    const closeAllDropdowns = () => closeOtherDropdowns(null);

    dropdowns.forEach((item) => {
      const summary = item.querySelector("summary");
      summary.addEventListener("click", (event) => {
        event.preventDefault();
        const shouldOpen = !item.open;
        closeOtherDropdowns(item);
        item.open = shouldOpen;
      });

      item.addEventListener("pointerenter", () => {
        if (window.innerWidth > 900 &&
            window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
          closeOtherDropdowns(item);
          item.open = true;
        }
      });
      item.addEventListener("pointerleave", () => {
        if (window.innerWidth > 900 &&
            window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
          item.open = false;
        }
      });
    });

    nav.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        closeAllDropdowns();
        nav.classList.remove("is-open");
        if (toggle) {
          toggle.setAttribute("aria-expanded", "false");
          toggle.setAttribute("aria-label", "Open navigation menu");
          toggle.textContent = "☰";
        }
      });
      if (!link.closest(".dropdown-menu")) {
        link.addEventListener("pointerenter", () => {
          if (window.innerWidth > 900) closeAllDropdowns();
        });
      }
    });

    document.addEventListener("click", (event) => {
      if (!nav.contains(event.target)) closeAllDropdowns();
    });
  }

  const closeMenu = () => {
    if (!nav || !toggle) return;
    nav.classList.remove("is-open");
    toggle.setAttribute("aria-expanded", "false");
    toggle.setAttribute("aria-label", "Open navigation menu");
    toggle.textContent = "☰";
    nav.querySelectorAll(".nav-dropdown").forEach((item) => { item.open = false; });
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
      if (event.key === "Escape") closeMenu();
    });
    window.addEventListener("resize", () => {
      if (window.innerWidth > 900) closeMenu();
    });
  }

  document.querySelectorAll("[data-year]").forEach((node) => {
    node.textContent = String(new Date().getFullYear());
  });
})();