(() => {
  "use strict";

  const library = document.getElementById("blog-library");
  if (!library) return;

  const grid = document.getElementById("blog-catalog-grid");
  const searchInput = document.getElementById("blog-search");
  const categoryFilters = document.getElementById("blog-category-filters");
  const keywordSuggestions = document.getElementById("blog-popular-keywords");
  const sortSelect = document.getElementById("blog-sort");
  const resultCount = document.getElementById("blog-result-count");
  const emptyState = document.getElementById("blog-empty-state");
  const pagination = document.getElementById("blog-pagination");
  const clearSearchButton = document.getElementById("blog-clear-search");
  const resetButton = document.getElementById("blog-reset-filters");

  if (!grid || !searchInput || !categoryFilters || !resultCount || !emptyState || !pagination) return;

  const CATEGORY_ORDER = [
    "AI & Machine Learning",
    "Cybersecurity & Privacy",
    "Software Engineering & Architecture",
    "Cloud, DevOps & Infrastructure",
    "Data Engineering & Databases",
    "Networking & Systems",
    "Technology Careers & Learning",
    "IT & Computer Science",
    "Emerging Technology",
    "Health & Public Awareness"
  ];

  const CATEGORY_IMAGES = {
    "AI & Machine Learning": "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1200&q=82",
    "Cybersecurity & Privacy": "https://images.unsplash.com/photo-1550751827-4bd374c3f58b?auto=format&fit=crop&w=1200&q=82",
    "Software Engineering & Architecture": "https://images.unsplash.com/photo-1555949963-aa79dcee981c?auto=format&fit=crop&w=1200&q=82",
    "Cloud, DevOps & Infrastructure": "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?auto=format&fit=crop&w=1200&q=82",
    "Data Engineering & Databases": "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=1200&q=82",
    "Networking & Systems": "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1200&q=82",
    "Technology Careers & Learning": "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=1200&q=82",
    "IT & Computer Science": "https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1200&q=82",
    "Emerging Technology": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1200&q=82",
    "Health & Public Awareness": "https://images.unsplash.com/photo-1572610865009-ac1ddf0189f5?auto=format&fit=crop&w=1200&q=82"
  };

  const POPULAR_KEYWORDS = [
    "AI agents",
    "Generative AI",
    "RAG",
    "Cybersecurity",
    "API security",
    "Cloud computing",
    "Databases",
    "Python",
    "Networking",
    "IT jobs abroad"
  ];

  const STOP_WORDS = new Set([
    "about", "after", "also", "and", "are", "article", "beginner", "best", "by",
    "can", "complete", "does", "explained", "for", "from", "get", "guide", "how",
    "into", "its", "learn", "more", "of", "on", "or", "our", "practical", "read",
    "should", "the", "their", "this", "to", "understand", "using", "vs", "what",
    "when", "where", "which", "with", "work", "your"
  ]);

  const QUERY_ALIASES = {
    "ai": ["artificial intelligence"],
    "ml": ["machine learning"],
    "llm": ["large language model", "large language models"],
    "rag": ["retrieval augmented generation"],
    "mfa": ["multi factor authentication", "two factor authentication", "2fa"],
    "2fa": ["multi factor authentication", "two factor authentication", "mfa"],
    "sso": ["single sign on"],
    "iam": ["identity access management"],
    "xss": ["cross site scripting"],
    "csrf": ["cross site request forgery"],
    "ssrf": ["server side request forgery"],
    "csp": ["content security policy"],
    "cdn": ["content delivery network"],
    "ci": ["continuous integration"],
    "cd": ["continuous delivery", "continuous deployment"],
    "tls": ["transport layer security", "https"],
    "https": ["tls", "transport layer security"],
    "dns": ["domain name system"],
    "mcp": ["model context protocol"],
    "vpn": ["virtual private network", "remote access"],
    "sql": ["relational database"],
    "nosql": ["non relational database"]
  };

  function cleanText(value) {
    return (value || "").replace(/\s+/g, " ").trim();
  }

  function normalise(value) {
    return cleanText(value)
      .normalize("NFKD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .replace(/[^a-z0-9+#.]+/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function slugify(value) {
    return normalise(value).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  }

  function resolveCategory(label, slug, title, description) {
    const meta = normalise(label);
    const parts = meta.split(/\s+[·|]\s+/);
    const major = parts[0] || "";
    const subtopic = parts.slice(1).join(" ");
    const slugText = normalise(slug);
    const combined = meta + " " + slugText + " " + normalise(title) + " " + normalise(description);

    if (major === "health" || slugText.includes("nipah") || combined.includes("nipah virus")) {
      return "Health & Public Awareness";
    }

    const explicitCareerSlugs = [
      "how to get an it job",
      "build an it portfolio",
      "continuous learning in technology careers",
      "ai engineer roadmap 2027",
      "cybersecurity career roadmap 2027",
      "data analyst roadmap",
      "devops roadmap"
    ];
    if (
      meta.includes("career") ||
      meta.includes("careers") ||
      meta.includes("job search") ||
      meta.includes("professional development") ||
      explicitCareerSlugs.some((term) => slugText.includes(normalise(term)))
    ) {
      return "Technology Careers & Learning";
    }

    if (
      major === "emerging technology" ||
      subtopic.startsWith("iot") ||
      subtopic.includes("quantum computing") ||
      subtopic.includes("edge computing")
    ) {
      return "Emerging Technology";
    }

    if (major === "artificial intelligence" || major === "ai" || major.startsWith("ai ")) {
      return "AI & Machine Learning";
    }

    if (
      major.startsWith("cybersecurity") ||
      major.startsWith("cyber security") ||
      major === "security" ||
      major.startsWith("network security") ||
      /ethical hacking|digital forensics|vulnerability management|security operations|threat modeling|incident response|secure coding|identity security|application security|browser security|cryptography|resilience and recovery|software supply chain/.test(subtopic)
    ) {
      return "Cybersecurity & Privacy";
    }

    if (
      major.startsWith("cloud") ||
      major.startsWith("devops") ||
      major === "web performance" ||
      /cloud computing|cloud security|kubernetes|containers|serverless|infrastructure|observability|cost management|devops|content delivery network|cdn/.test(subtopic)
    ) {
      return "Cloud, DevOps & Infrastructure";
    }

    if (
      major.startsWith("data") ||
      major.startsWith("database") ||
      /data engineering|data science|analytics architecture|sql performance|data modelling|stream processing|database/.test(subtopic)
    ) {
      return "Data Engineering & Databases";
    }

    if (
      major.startsWith("network") ||
      major === "computer networking" ||
      major === "linux" ||
      major === "operating systems" ||
      /dns fundamentals|ip addressing|web protocols|traffic management|transport security|remote access|computer networking|networking|distributed computing/.test(subtopic) ||
      slugText.includes("distributed systems") ||
      slugText.includes("systemd linux")
    ) {
      return "Networking & Systems";
    }

    if (
      major.startsWith("software") ||
      major === "architecture" ||
      /api design|api architecture|api development|version control|quality assurance|python|programming languages|web development|real time applications|performance engineering|design principles|maintainability|system design|network gateways/.test(subtopic)
    ) {
      return "Software Engineering & Architecture";
    }

    if (
      major === "it" ||
      major.startsWith("it ") ||
      major.startsWith("computer science") ||
      major === "computer fundamentals" ||
      combined.includes("data structures and algorithms") ||
      combined.includes("how computers work")
    ) {
      if (subtopic.includes("cloud computing")) return "Cloud, DevOps & Infrastructure";
      if (subtopic.includes("computer networking")) return "Networking & Systems";
      if (subtopic.includes("career") || subtopic.includes("education")) return "Technology Careers & Learning";
      return "IT & Computer Science";
    }

    if (/cloud|devops|kubernetes|docker|serverless|infrastructure/.test(combined)) {
      return "Cloud, DevOps & Infrastructure";
    }
    if (/cybersecurity|ethical hacking|penetration testing|vulnerability|phishing|ransomware|security/.test(combined)) {
      return "Cybersecurity & Privacy";
    }
    if (/artificial intelligence|machine learning|large language model|generative ai|retrieval augmented generation/.test(combined)) {
      return "AI & Machine Learning";
    }
    if (/database|sql|data engineering|data pipeline|analytics/.test(combined)) {
      return "Data Engineering & Databases";
    }
    if (/network|dns|ipv6|tls|vpn|linux|operating system/.test(combined)) {
      return "Networking & Systems";
    }
    if (/software|api|programming|python|typescript|architecture/.test(combined)) {
      return "Software Engineering & Architecture";
    }
    return "IT & Computer Science";
  }

  function extractArticle(node) {
    const link = node.querySelector('a[href*="/en/blogs/"]');
    if (!link) return null;

    let url;
    try {
      url = new URL(link.getAttribute("href"), window.location.origin);
    } catch (_error) {
      return null;
    }

    const match = url.pathname.match(/\/en\/blogs\/([^/]+)\/?/);
    if (!match) return null;

    const slug = decodeURIComponent(match[1]);
    const titleNode = node.querySelector(".blog-topic-copy h3, .blog-list-copy h3, h3");
    const descriptionNode = node.querySelector(".blog-topic-copy p, .blog-list-copy p, p");
    const categoryNode = node.querySelector(".blog-category, .blog-meta-chip, .tag");
    const imageNode = node.querySelector("img");
    const title = cleanText(titleNode && titleNode.textContent);
    if (!title) return null;

    const description = cleanText(descriptionNode && descriptionNode.textContent);
    const originalCategory = cleanText(categoryNode && categoryNode.textContent);
    const category = resolveCategory(originalCategory, slug, title, description);
    const subtopic = originalCategory.split(/[·|]/).slice(1).join(" ").trim();
    const image = imageNode ? (imageNode.currentSrc || imageNode.src || imageNode.getAttribute("src")) : "";
    const imageAlt = imageNode ? cleanText(imageNode.getAttribute("alt")) : "";

    return {
      slug,
      href: "/en/blogs/" + slug + "/",
      title,
      description,
      originalCategory,
      subtopic,
      category,
      image,
      imageAlt,
      searchText: ""
    };
  }

  function makeSearchText(item) {
    let value = [
      item.slug.replace(/-/g, " "),
      item.title,
      item.description,
      item.originalCategory,
      item.subtopic,
      item.category
    ].join(" ");
    const normal = normalise(value);
    const synonymPairs = [
      ["artificial intelligence", "ai"],
      ["machine learning", "ml"],
      ["large language model", "llm"],
      ["retrieval augmented generation", "rag"],
      ["multi factor authentication", "mfa"],
      ["two factor authentication", "2fa"],
      ["single sign on", "sso"],
      ["identity access management", "iam"],
      ["cross site scripting", "xss"],
      ["cross site request forgery", "csrf"],
      ["server side request forgery", "ssrf"],
      ["content security policy", "csp"],
      ["content delivery network", "cdn"],
      ["domain name system", "dns"],
      ["model context protocol", "mcp"],
      ["virtual private network", "vpn"],
      ["transport layer security", "tls"]
    ];
    synonymPairs.forEach((pair) => {
      if (normal.includes(pair[0]) || normal.includes(pair[1])) value += " " + pair[0] + " " + pair[1];
    });
    return normalise(value);
  }

  function makeTags(item) {
    const tags = [];
    if (item.subtopic) tags.push(item.subtopic);

    const words = normalise(item.slug.replace(/-/g, " ") + " " + item.title)
      .split(" ")
      .filter((word) => word.length > 2 && !STOP_WORDS.has(word));

    words.forEach((word) => {
      if (tags.length >= 3) return;
      const display = word.toUpperCase() === word ? word : word.charAt(0).toUpperCase() + word.slice(1);
      if (!tags.some((tag) => normalise(tag) === word)) tags.push(display);
    });

    return tags.slice(0, 3);
  }

  const bySlug = new Map();
  const sourceNodes = [
    ...document.querySelectorAll(".blog-topic-card"),
    ...document.querySelectorAll(".blog-list-card"),
    ...document.querySelectorAll("section.section-muted .card")
  ];

  sourceNodes.forEach((node) => {
    const item = extractArticle(node);
    if (item && !bySlug.has(item.slug)) bySlug.set(item.slug, item);
  });

  const articles = Array.from(bySlug.values());
  articles.forEach((item) => {
    item.tags = makeTags(item);
    item.searchText = makeSearchText(item) + " " + normalise(item.tags.join(" "));
  });

  if (!articles.length) return;

  const categoryCounts = new Map();
  articles.forEach((item) => {
    categoryCounts.set(item.category, (categoryCounts.get(item.category) || 0) + 1);
  });

  let activeCategory = "all";
  let activeQuery = "";
  let activeSort = "recommended";
  let currentPage = 1;
  const pageSize = 12;

  function categoryButton(label, key, count, active) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "blog-filter-chip" + (active ? " is-active" : "");
    button.dataset.category = key;
    button.setAttribute("aria-pressed", active ? "true" : "false");

    const name = document.createElement("span");
    name.textContent = label;
    const number = document.createElement("span");
    number.className = "blog-filter-count";
    number.textContent = String(count);
    button.append(name, number);
    return button;
  }

  const allButton = categoryButton("All articles", "all", articles.length, true);
  categoryFilters.appendChild(allButton);

  CATEGORY_ORDER.forEach((category) => {
    const count = categoryCounts.get(category) || 0;
    if (!count) return;
    categoryFilters.appendChild(categoryButton(category, slugify(category), count, false));
  });

  POPULAR_KEYWORDS.forEach((keyword) => {
    if (!keywordSuggestions) return;
    const button = document.createElement("button");
    button.type = "button";
    button.className = "blog-keyword-button";
    button.dataset.keyword = keyword;
    button.textContent = keyword;
    keywordSuggestions.appendChild(button);
  });

  function queryTokens(query) {
    return normalise(query)
      .split(" ")
      .filter((token) => token && !STOP_WORDS.has(token));
  }

  function matchesQuery(item, query) {
    if (!query) return true;
    const normalQuery = normalise(query);
    if (item.searchText.includes(normalQuery)) return true;

    const tokens = queryTokens(query);
    if (!tokens.length) return true;

    return tokens.every((token) => {
      if (item.searchText.includes(token)) return true;
      const aliases = QUERY_ALIASES[token] || [];
      return aliases.some((alias) => item.searchText.includes(normalise(alias)));
    });
  }

  function relevanceScore(item, query) {
    const tokens = queryTokens(query);
    let score = item.searchText.includes(normalise(query)) ? 20 : 0;
    const title = normalise(item.title);
    const description = normalise(item.description);
    tokens.forEach((token) => {
      if (title.includes(token)) score += 8;
      else if (item.searchText.includes(token)) score += 3;
      if (description.includes(token)) score += 2;
    });
    return score;
  }

  function filteredArticles() {
    let results = articles.filter((item) => {
      const categoryMatches = activeCategory === "all" || slugify(item.category) === activeCategory;
      return categoryMatches && matchesQuery(item, activeQuery);
    });

    if (activeSort === "title-asc") {
      results.sort((a, b) => a.title.localeCompare(b.title));
    } else if (activeSort === "title-desc") {
      results.sort((a, b) => b.title.localeCompare(a.title));
    } else if (activeQuery) {
      results.sort((a, b) => relevanceScore(b, activeQuery) - relevanceScore(a, activeQuery));
    }

    return results;
  }

  function addTagButton(container, label) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "blog-card-tag";
    button.dataset.keyword = label;
    button.textContent = label;
    container.appendChild(button);
  }

  function createArticleCard(item) {
    const article = document.createElement("article");
    article.className = "blog-topic-card blog-catalog-card";

    const imageLink = document.createElement("a");
    imageLink.className = "blog-topic-image";
    imageLink.href = item.href;
    imageLink.setAttribute("aria-label", "Read " + item.title);

    const image = document.createElement("img");
    image.src = item.image || CATEGORY_IMAGES[item.category] || CATEGORY_IMAGES["IT & Computer Science"];
    image.alt = item.imageAlt || item.title;
    image.loading = "lazy";
    image.decoding = "async";
    image.width = 800;
    image.height = 533;
    imageLink.appendChild(image);

    const copy = document.createElement("div");
    copy.className = "blog-topic-copy";

    const category = document.createElement("span");
    category.className = "blog-category";
    category.textContent = item.category;

    const heading = document.createElement("h3");
    const titleLink = document.createElement("a");
    titleLink.href = item.href;
    titleLink.textContent = item.title;
    heading.appendChild(titleLink);

    const description = document.createElement("p");
    description.textContent = item.description;

    const tags = document.createElement("div");
    tags.className = "blog-card-keywords";
    tags.setAttribute("aria-label", "Search related keywords");
    item.tags.forEach((tag) => addTagButton(tags, tag));

    const readLink = document.createElement("a");
    readLink.className = "text-link";
    readLink.href = item.href;
    readLink.textContent = "Read the guide →";

    copy.append(category, heading, description, tags, readLink);
    article.append(imageLink, copy);
    return article;
  }

  function saveStateToUrl() {
    const url = new URL(window.location.href);
    if (activeQuery) url.searchParams.set("q", activeQuery);
    else url.searchParams.delete("q");

    if (activeCategory !== "all") url.searchParams.set("category", activeCategory);
    else url.searchParams.delete("category");

    if (activeSort !== "recommended") url.searchParams.set("sort", activeSort);
    else url.searchParams.delete("sort");

    if (currentPage > 1) url.searchParams.set("page", String(currentPage));
    else url.searchParams.delete("page");

    window.history.replaceState({}, "", url.pathname + url.search + url.hash);
  }

  function renderPagination(totalPages) {
    pagination.replaceChildren();
    if (totalPages <= 1) {
      pagination.hidden = true;
      return;
    }

    pagination.hidden = false;

    const previous = document.createElement("button");
    previous.type = "button";
    previous.className = "blog-page-button";
    previous.textContent = "Previous";
    previous.disabled = currentPage <= 1;
    previous.addEventListener("click", () => {
      if (currentPage > 1) {
        currentPage -= 1;
        render();
        library.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    });

    const status = document.createElement("span");
    status.className = "blog-page-status";
    status.textContent = "Page " + currentPage + " of " + totalPages;

    const next = document.createElement("button");
    next.type = "button";
    next.className = "blog-page-button";
    next.textContent = "Next";
    next.disabled = currentPage >= totalPages;
    next.addEventListener("click", () => {
      if (currentPage < totalPages) {
        currentPage += 1;
        render();
        library.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    });

    pagination.append(previous, status, next);
  }

  function render() {
    const results = filteredArticles();
    const totalPages = Math.max(1, Math.ceil(results.length / pageSize));
    currentPage = Math.min(Math.max(currentPage, 1), totalPages);

    const startIndex = (currentPage - 1) * pageSize;
    const visible = results.slice(startIndex, startIndex + pageSize);
    grid.replaceChildren();

    visible.forEach((item) => grid.appendChild(createArticleCard(item)));

    if (results.length) {
      const first = startIndex + 1;
      const last = Math.min(startIndex + visible.length, results.length);
      resultCount.textContent = "Showing " + first + "–" + last + " of " + results.length + " guides";
      emptyState.hidden = true;
      grid.hidden = false;
    } else {
      resultCount.textContent = "No guides match the current search and filters.";
      emptyState.hidden = false;
      grid.hidden = true;
    }

    categoryFilters.querySelectorAll("[data-category]").forEach((button) => {
      const selected = button.dataset.category === activeCategory;
      button.classList.toggle("is-active", selected);
      button.setAttribute("aria-pressed", selected ? "true" : "false");
    });

    renderPagination(totalPages);
    saveStateToUrl();
  }

  function setSearch(value) {
    activeQuery = cleanText(value);
    searchInput.value = activeQuery;
    currentPage = 1;
    render();
  }

  categoryFilters.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-category]");
    if (!button) return;
    activeCategory = button.dataset.category || "all";
    currentPage = 1;
    render();
  });

  searchInput.addEventListener("input", () => {
    activeQuery = searchInput.value;
    currentPage = 1;
    render();
  });

  if (keywordSuggestions) {
    keywordSuggestions.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-keyword]");
      if (!button) return;
      activeCategory = "all";
      setSearch(button.dataset.keyword || "");
      searchInput.focus();
    });
  }

  grid.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-keyword]");
    if (!button) return;
    activeCategory = "all";
    setSearch(button.dataset.keyword || "");
    searchInput.focus();
  });

  clearSearchButton?.addEventListener("click", () => {
    setSearch("");
    searchInput.focus();
  });

  resetButton?.addEventListener("click", () => {
    activeCategory = "all";
    activeSort = "recommended";
    if (sortSelect) sortSelect.value = activeSort;
    setSearch("");
  });

  emptyState.querySelector("button[data-reset]")?.addEventListener("click", () => {
    activeCategory = "all";
    activeSort = "recommended";
    if (sortSelect) sortSelect.value = activeSort;
    setSearch("");
  });

  sortSelect?.addEventListener("change", () => {
    activeSort = sortSelect.value;
    currentPage = 1;
    render();
  });

  const params = new URLSearchParams(window.location.search);
  const requestedQuery = params.get("q") || "";
  const requestedCategory = params.get("category") || "all";
  const requestedSort = params.get("sort") || "recommended";
  const validCategories = new Set(["all", ...Array.from(categoryCounts.keys()).map(slugify)]);

  activeQuery = requestedQuery;
  activeCategory = validCategories.has(requestedCategory) ? requestedCategory : "all";
  activeSort = ["recommended", "title-asc", "title-desc"].includes(requestedSort) ? requestedSort : "recommended";
  currentPage = Math.max(1, parseInt(params.get("page") || "1", 10) || 1);

  searchInput.value = activeQuery;
  if (sortSelect) sortSelect.value = activeSort;

  // Replace the original multi-section list only after the complete catalogue is ready.
  render();
  document.querySelector(".blog-list-section")?.setAttribute("hidden", "");
  document.querySelectorAll(".blog-topics-section, section.section-muted").forEach((section) => section.setAttribute("hidden", ""));
  library.hidden = false;
  document.body.classList.add("blog-library-ready");

  if (articles.length !== 149) {
    console.warn("Blog library detected " + articles.length + " unique article pages; expected 149.");
  }

  window.addEventListener("popstate", () => {
    const state = new URLSearchParams(window.location.search);
    activeQuery = state.get("q") || "";
    activeCategory = validCategories.has(state.get("category") || "all") ? (state.get("category") || "all") : "all";
    activeSort = ["recommended", "title-asc", "title-desc"].includes(state.get("sort") || "recommended") ? (state.get("sort") || "recommended") : "recommended";
    currentPage = Math.max(1, parseInt(state.get("page") || "1", 10) || 1);
    searchInput.value = activeQuery;
    if (sortSelect) sortSelect.value = activeSort;
    render();
  });
})();