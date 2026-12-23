(() => {
  const titleIcon = "/SITER%20Academy%20Norway%20-Title%20logo.png";

  // The square title mark is the browser/tab icon. The horizontal
  // SITER wordmark remains the logo used inside the site header/footer.
  const installTitleIcon = () => {
    document.querySelectorAll(
      'link[rel~="icon"], link[rel="shortcut icon"], link[rel="apple-touch-icon"]'
    ).forEach((link) => link.remove());

    const favicon = document.createElement("link");
    favicon.rel = "icon";
    favicon.type = "image/png";
    favicon.href = titleIcon;
    document.head.appendChild(favicon);

    const touchIcon = document.createElement("link");
    touchIcon.rel = "apple-touch-icon";
    touchIcon.href = titleIcon;
    document.head.appendChild(touchIcon);
  };
  installTitleIcon();

  // Establish connections early for the remotely hosted page and hero imagery.
  const addPreconnect = (url, crossOrigin = false) => {
    if (document.querySelector('link[rel="preconnect"][href="' + url + '"]')) return;
    const link = document.createElement("link");
    link.rel = "preconnect";
    link.href = url;
    if (crossOrigin) link.crossOrigin = "anonymous";
    document.head.appendChild(link);
  };
  addPreconnect("https://fonts.googleapis.com");
  addPreconnect("https://fonts.gstatic.com", true);
  addPreconnect("https://images.unsplash.com");

  // Keep visible images eager; defer offscreen images and decode asynchronously.
  document.querySelectorAll("img").forEach((img) => {
    if (!img.hasAttribute("decoding")) img.decoding = "async";
    if (!img.hasAttribute("loading") && !img.hasAttribute("fetchpriority")) {
      const bounds = img.getBoundingClientRect();
      if (bounds.top > window.innerHeight * 1.25) img.loading = "lazy";
    }
  });

  const currentPath = window.location.pathname
    .replace(/index\.html$/, "")
    .replace(/\/{2,}/g, "/") || "/";

  const isCurrent = (href) => href === "/"
    ? currentPath === "/"
    : currentPath === href || currentPath.startsWith(href);

  const header = document.querySelector(".site-header");
  const toggle = document.querySelector(".menu-toggle");
  const nav = document.querySelector(".site-nav");

  // Existing destinations are retained; these labels match the refreshed
  // site navigation requested for SITER Academy Norway.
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
      ["EJITE Journal", "/ejite/"],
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
      ["Blogs", "/blogs/"],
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
      const currentPageInGroup = group.links.some(([, href]) => isCurrent(href));
      const currentAttribute = currentPageInGroup ? ' aria-current="page"' : "";
      // Never auto-expand a submenu just because its destination page is active.
      // The active top-level label is still highlighted for orientation.
      return '<details class="nav-dropdown">' +
        '<summary' + currentAttribute + '>' + group.label + '</summary>' +
        '<div class="dropdown-menu">' +
        group.links.map(([label, href]) => linkMarkup(label, href)).join("") +
        '</div></details>';
    }).join("");

    if (document.documentElement.lang === "en") {
      const consultationLink = document.createElement("a");
      consultationLink.className = "consultation-nav-link";
      consultationLink.href = "https://calendly.com/siter/consultation";
      consultationLink.target = "_blank";
      consultationLink.rel = "noopener noreferrer";
      consultationLink.textContent = "Book a consultation";
      nav.appendChild(consultationLink);
    }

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

      // Click/tap and keyboard users can open the menu through its summary.
      // Desktop hover is handled by real pointer movement on the nav below.
    });

    const supportsDesktopHover = () =>
      window.innerWidth > 980 &&
      window.matchMedia("(hover: hover) and (pointer: fine)").matches;

    // pointerenter can fire as soon as a new page is painted under a stationary
    // cursor. Opening on pointermove instead prevents a dropdown from covering
    // the destination page after a link navigation.
    nav.addEventListener("pointermove", (event) => {
      if (!supportsDesktopHover() || event.pointerType !== "mouse") return;
      const target = event.target instanceof Element ? event.target : null;
      const hoveredDropdown = target ? target.closest(".nav-dropdown") : null;

      if (hoveredDropdown && nav.contains(hoveredDropdown)) {
        closeOtherDropdowns(hoveredDropdown);
        hoveredDropdown.open = true;
      } else {
        closeAllDropdowns();
      }
    });

    nav.addEventListener("pointerleave", () => {
      if (supportsDesktopHover()) closeAllDropdowns();
    });

    nav.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        closeAllDropdowns();
        nav.classList.remove("is-open");
        if (toggle) {
          toggle.setAttribute("aria-expanded", "false");
          toggle.setAttribute("aria-label", "Open navigation menu");
          toggle.textContent = "☰";
          document.body.classList.remove("mobile-menu-open");
        }
      });
      if (!link.closest(".dropdown-menu")) {
        link.addEventListener("pointerenter", () => {
          if (window.innerWidth > 980) closeAllDropdowns();
        });
      }
    });

    document.addEventListener("click", (event) => {
      if (!nav.contains(event.target)) closeAllDropdowns();
    });
  }

  const closeMenu = (restoreFocus = false) => {
    if (!nav || !toggle) return;
    nav.classList.remove("is-open");
    document.body.classList.remove("mobile-menu-open");
    toggle.setAttribute("aria-expanded", "false");
    toggle.setAttribute("aria-label", "Open navigation menu");
    toggle.textContent = "☰";
    nav.querySelectorAll(".nav-dropdown").forEach((item) => { item.open = false; });
    nav.querySelectorAll(".locale-menu").forEach((menu) => { menu.hidden = true; });
    nav.querySelectorAll(".locale-switcher").forEach((switcher) => {
      switcher.classList.remove("is-open");
      const trigger = switcher.querySelector(".locale-trigger");
      if (trigger) trigger.setAttribute("aria-expanded", "false");
    });
    if (restoreFocus) toggle.focus();
  };

  if (toggle && nav) {
    toggle.addEventListener("click", () => {
      const willOpen = !nav.classList.contains("is-open");
      nav.classList.toggle("is-open", willOpen);
      toggle.setAttribute("aria-expanded", String(willOpen));
      toggle.setAttribute("aria-label", willOpen ? "Close navigation menu" : "Open navigation menu");
      toggle.textContent = willOpen ? "×" : "☰";
      document.body.classList.toggle("mobile-menu-open", willOpen);
      if (willOpen && header) header.classList.remove("is-scroll-hidden");
    });

    document.addEventListener("pointerdown", (event) => {
      if (
        window.innerWidth <= 980 &&
        nav.classList.contains("is-open") &&
        !nav.contains(event.target) &&
        !toggle.contains(event.target)
      ) {
        closeMenu();
      }
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && nav.classList.contains("is-open")) {
        event.preventDefault();
        closeMenu(true);
      }
    });
    window.addEventListener("resize", () => {
      if (window.innerWidth > 980) closeMenu();
    });
  }

  // Responsive header follows scroll direction on every screen size: hide down, reveal up.
  if (header) {
    let lastHeaderScrollY = Math.max(0, window.scrollY || 0);
    let headerScrollScheduled = false;
    const revealHeader = () => header.classList.remove("is-scroll-hidden");
    const updateHeaderVisibility = () => {
      const currentY = Math.max(0, window.scrollY || 0);
      const delta = currentY - lastHeaderScrollY;
      const menuIsOpen = Boolean(nav && nav.classList.contains("is-open"));
      if (currentY <= 88 || menuIsOpen) {
        revealHeader();
      } else if (delta > 6) {
        header.classList.add("is-scroll-hidden");
      } else if (delta < -5) {
        revealHeader();
      }
      lastHeaderScrollY = currentY;
      headerScrollScheduled = false;
    };
    window.addEventListener("scroll", () => {
      if (headerScrollScheduled) return;
      headerScrollScheduled = true;
      window.requestAnimationFrame(updateHeaderVisibility);
    }, { passive: true });
    header.addEventListener("focusin", revealHeader);
    window.addEventListener("resize", () => {
      lastHeaderScrollY = Math.max(0, window.scrollY || 0);
      revealHeader();
    }, { passive: true });
  }
  // Free Unsplash CDN photographs are matched to the subject of each page.
  // Backgrounds are decorative; page headings and copy remain the source of
  // meaning, so the images do not introduce factual claims.
  const unsplash = (photoId, width = 2200) =>
    'url("https://images.unsplash.com/' + photoId +
    '?auto=format&fit=crop&w=' + width + '&q=85")';

  const pageHero = document.querySelector(".page-hero");
  if (pageHero) {
    const pageImageGroups = [
      [/cyber|security|network|cisco|linux|azure-security/i, "photo-1550751827-4bd374c3f58b"],
      [/artificial-intelligence|ai-engineer|ai-tools/i, "photo-1677442135703-1787eea5ce01"],
      [/data|analytics|business-intelligence/i, "photo-1551288049-bebda4e38f71"],
      [/full-stack|software|web-development/i, "photo-1547658719-da2b51169166"],
      [/cloud|azure/i, "photo-1451187580459-43490279c0fa"],
      [/research|journal|ejite|conference|faculty/i, "photo-1553877522-43269d4ea984"],
      [/career|admission|talent|job|training|learning|language|course|program|certification/i, "photo-1541339907198-e08756dedf3f"]
    ];
    const match = pageImageGroups.find(([pattern]) => pattern.test(currentPath));
    const selectedPhoto = match ? match[1] : "photo-1522071820081-009f0129c71c";
    const pageHeroUrl = "https://images.unsplash.com/" + selectedPhoto + "?auto=format&fit=crop&w=2200&q=85";
    const pageHeroPreload = document.createElement("link");
    pageHeroPreload.rel = "preload";
    pageHeroPreload.as = "image";
    pageHeroPreload.href = pageHeroUrl;
    pageHeroPreload.fetchPriority = "high";
    document.head.appendChild(pageHeroPreload);
    pageHero.style.setProperty("--page-hero-image", unsplash(selectedPhoto));
  }

  // Homepage rotating hero. The pause control, previous/next buttons and
  // slide selectors keep the carousel usable without relying on autoplay.
  const slider = document.querySelector("[data-hero-slider]");
  if (slider) {
    const slides = Array.from(slider.querySelectorAll("[data-hero-slide]"));
    const dots = Array.from(slider.querySelectorAll("[data-hero-dot]"));
    const previous = slider.querySelector("[data-hero-prev]");
    const next = slider.querySelector("[data-hero-next]");
    const pause = slider.querySelector("[data-hero-pause]");
    const pauseLabel = pause && pause.querySelector("[data-hero-pause-label]");
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let activeIndex = Math.max(0, slides.findIndex((slide) => slide.classList.contains("is-active")));
    let paused = reduceMotion;
    let timer = null;

    // Preload the active slide's background image so it can become the LCP asset sooner.
    const firstPhotoId = slides[activeIndex] && slides[activeIndex].getAttribute("data-photo");
    if (firstPhotoId) {
      const preload = document.createElement("link");
      preload.rel = "preload";
      preload.as = "image";
      preload.href = "https://images.unsplash.com/" + firstPhotoId + "?auto=format&fit=crop&w=2400&q=85";
      preload.fetchPriority = "high";
      document.head.appendChild(preload);
    }

    slides.forEach((slide) => {
      const photoId = slide.getAttribute("data-photo");
      if (photoId) slide.style.setProperty("--slide-image", unsplash(photoId, 2400));
    });

    const renderSlide = (index) => {
      activeIndex = (index + slides.length) % slides.length;
      slides.forEach((slide, i) => {
        const active = i === activeIndex;
        slide.classList.toggle("is-active", active);
        slide.setAttribute("aria-hidden", String(!active));
      });
      dots.forEach((dot, i) => {
        dot.setAttribute("aria-pressed", String(i === activeIndex));
      });
    };

    const stopAutoplay = () => {
      if (timer !== null) window.clearInterval(timer);
      timer = null;
    };
    const startAutoplay = () => {
      stopAutoplay();
      if (!paused && slides.length > 1) {
        timer = window.setInterval(() => renderSlide(activeIndex + 1), 6500);
      }
    };
    const updatePauseControl = () => {
      if (!pause) return;
      pause.setAttribute("aria-pressed", String(paused));
      pause.setAttribute("aria-label", paused ? "Play slideshow" : "Pause slideshow");
      if (pauseLabel) pauseLabel.textContent = paused ? "Play" : "Pause";
    };

    renderSlide(activeIndex);
    updatePauseControl();
    startAutoplay();

    if (previous) previous.addEventListener("click", () => {
      renderSlide(activeIndex - 1);
      startAutoplay();
    });
    if (next) next.addEventListener("click", () => {
      renderSlide(activeIndex + 1);
      startAutoplay();
    });
    dots.forEach((dot) => {
      dot.addEventListener("click", () => {
        const index = Number(dot.getAttribute("data-hero-dot"));
        if (Number.isInteger(index)) renderSlide(index);
        startAutoplay();
      });
    });
    if (pause) pause.addEventListener("click", () => {
      paused = !paused;
      updatePauseControl();
      startAutoplay();
    });
    document.addEventListener("visibilitychange", () => {
      if (document.hidden) stopAutoplay();
      else startAutoplay();
    });
    window.addEventListener("pagehide", stopAutoplay);
  }


  // Show both official SITER Academy locations consistently across the main site.
  const installOfficeAddresses = () => {
    const footer = document.querySelector(".site-footer");
    const footerContainer = footer && footer.querySelector(".container");
    const footerGrid = footerContainer && footerContainer.querySelector(".footer-grid");
    if (!footerContainer || !footerGrid || footerContainer.querySelector(".footer-addresses")) return;

    const section = document.createElement("section");
    section.className = "footer-addresses";
    section.setAttribute("aria-labelledby", "footer-addresses-title");

    const heading = document.createElement("h2");
    heading.className = "footer-addresses-title";
    heading.id = "footer-addresses-title";
    heading.textContent = "Our offices";
    section.appendChild(heading);

    const grid = document.createElement("div");
    grid.className = "footer-address-grid";

    const createAddress = (label, organisation, lines) => {
      const wrapper = document.createElement("div");
      wrapper.className = "footer-address";
      const tag = document.createElement("p");
      tag.className = "footer-address-label";
      tag.textContent = label;
      const name = document.createElement("strong");
      name.textContent = organisation;
      const address = document.createElement("address");
      lines.forEach((line) => {
        const span = document.createElement("span");
        span.textContent = line;
        address.appendChild(span);
      });
      wrapper.append(tag, name, address);
      return wrapper;
    };

    grid.append(
      createAddress("Norway · Academy office", "SITER Academy Norway", [
        "Langenesvegen 25",
        "5258 Blomsterdalen",
        "Bergen, Norway"
      ]),
      createAddress("India · Registered office", "SITER Academy", [
        "5A, 1A Cross Road",
        "Dollar Scheme Colony, BTM 1st Stage",
        "Bengaluru 560068, India"
      ])
    );
    section.appendChild(grid);
    footerGrid.insertAdjacentElement("afterend", section);
  };
  installOfficeAddresses();

  document.querySelectorAll("[data-year]").forEach((node) => {
    node.textContent = String(new Date().getFullYear());
  });
  const localeSwitcherScript = document.createElement("script");
  localeSwitcherScript.src = "/assets/js/locale-switcher.js";
  localeSwitcherScript.defer = true;
  document.body.appendChild(localeSwitcherScript);
})();