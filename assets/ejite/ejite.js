(() => {
const iconPath="/ejite/ejite-logo%20title.png",brandPath="/ejite/ejite-logo.png";
// Keep the journal masthead clean: remove the old strapline strip and stock-image credits from visible pages.
document.querySelectorAll(".ejite-topbar,.ejite-photo-credit,.ejite-image-caption").forEach(node=>node.remove());
document.querySelectorAll(".ejite-photo-card figcaption small").forEach(node=>node.remove());
document.querySelectorAll(".ejite-translate").forEach(node=>node.remove());

// Establish CDN connections and reduce offscreen image work. The first visible hero
// image remains eager/high priority; decorative and below-the-fold images are deferred.
[
  ["https://fonts.googleapis.com", false],
  ["https://fonts.gstatic.com", true],
  ["https://images.unsplash.com", false],
  ["https://images.pexels.com", false],
  ["https://cdn.pixabay.com", false]
].forEach(([url, crossOrigin]) => {
  if (document.querySelector('link[rel="preconnect"][href="' + url + '"]')) return;
  const link = document.createElement("link");
  link.rel = "preconnect";
  link.href = url;
  if (crossOrigin) link.crossOrigin = "anonymous";
  document.head.appendChild(link);
});
document.querySelectorAll("img").forEach((img) => {
  if (!img.hasAttribute("decoding")) img.decoding = "async";
  if (!img.hasAttribute("loading") && !img.hasAttribute("fetchpriority")) {
    const bounds = img.getBoundingClientRect();
    if (bounds.top > window.innerHeight * 1.25) img.loading = "lazy";
  }
});
const journalHeroImage = document.querySelector(".ejite-home-hero .ejite-hero-image img");
if (journalHeroImage) {
  journalHeroImage.loading = "eager";
  journalHeroImage.fetchPriority = "high";
}

// Use free Unsplash image-CDN photography matched to each journal page topic.
const rawJournalPath = window.location.pathname.replace(/\/index\.html$/, "").replace(/\/+$/, "");
const journalPath = rawJournalPath.replace(/^\/ejite\/[a-z]{2}(?=\/|$)/, "/ejite");
const journalRoute = journalPath.replace(/^\/ejite\/?/, "");
const pageImages = [
  [/contact/, "photo-1497366754035-f200968a6e72", "A calm professional office environment"],
  [/aims-scope/, "photo-1532094349884-543bc11b234d", "A modern scientific research laboratory"],
  [/call-for-papers|submission-guidelines|author-registration/, "photo-1455390582262-044cdead277a", "A researcher preparing a manuscript at a desk"],
  [/for-reviewers|peer-review|publication-ethics|plagiarism-policy/, "photo-1454165804606-c3d57bc86b40", "Colleagues reviewing research documents together"],
  [/editorial|message-from-editor-in-chief|about-publisher/, "photo-1521737711867-e3b97375f902", "An academic team meeting"],
  [/archives|latest-issues|open-access/, "photo-1481627834876-b7833e8f5570", "A university research library"],
  [/publication-process|proceedings/, "photo-1591115765373-5207764f72e7", "An academic conference auditorium"],
  [/publication-fees/, "photo-1554224155-6726b3ff858f", "Financial records arranged on a desk"],
  [/privacy-policy|terms-and-conditions|corrections-retractions/, "photo-1450101499163-c8848c66ca85", "A professional reviewing formal documents"],
  [/paperchair|login|institute-registration|editor-login/, "photo-1518770660439-4636190af475", "A detailed view of electronic technology"],
  [/about/, "photo-1523240795612-9a054b0db644", "Students collaborating in a university setting"]
];
const pageImage = pageImages.find(([pattern]) => pattern.test(journalRoute)) || pageImages[pageImages.length - 1];
const imageUrl = "https://images.unsplash.com/" + pageImage[1] + "?auto=format&fit=crop&w=1200&q=85";

const pageHero = document.querySelector(".ejite-page-hero");
if (pageHero && !pageHero.querySelector(".ejite-page-hero-media")) {
  const wrap = pageHero.querySelector(":scope > .ejite-wrap");
  if (wrap) {
    const copy = document.createElement("div");
    copy.className = "ejite-page-hero-copy";
    while (wrap.firstChild) copy.appendChild(wrap.firstChild);

    const figure = document.createElement("figure");
    figure.className = "ejite-page-hero-media";
    const image = document.createElement("img");
    image.src = imageUrl;
    image.alt = pageImage[2];
    image.loading = "eager";
    image.decoding = "async";
    image.fetchPriority = "high";
    const pageHeroPreload = document.createElement("link");
    pageHeroPreload.rel = "preload";
    pageHeroPreload.as = "image";
    pageHeroPreload.href = imageUrl;
    pageHeroPreload.fetchPriority = "high";
    document.head.appendChild(pageHeroPreload);
    figure.appendChild(image);

    wrap.append(copy, figure);
    pageHero.classList.add("ejite-page-hero-has-image");
  }
}

const localizedJournalHome = document.querySelector(".ejite-home-hero");
if (localizedJournalHome && !localizedJournalHome.querySelector(".ejite-hero-image")) {
  localizedJournalHome.classList.add("ejite-localized-home-hero");
  localizedJournalHome.style.setProperty("--ejite-home-photo", imageUrl);
}

const localRoute=(href,label="")=>{let u;try{u=new URL(href,location.origin)}catch{return href}if(!["ejite.no","www.ejite.no"].includes(u.hostname.toLowerCase()))return href;let p=u.pathname.toLowerCase();if(p.startsWith("/sign-up"))return/review/i.test(label)?"/ejite/reviewer-registration/":"/ejite/author-registration/";if(p==="/sign"||p.startsWith("/sign/"))return"/ejite/reviewer-registration/";if(p.startsWith("/institute-registration"))return"/ejite/institute-registration/";if(p.startsWith("/admn-login"))return"/ejite/editor-login/";if(p.startsWith("/login"))return"/ejite/login/";if(p.includes("symposium-proceedings"))return"/ejite/proceedings/international-symposium-2025/";if(p.startsWith("/conference"))return"/ejite/proceedings/iciteb-2024/";if(p.startsWith("/latest-issues"))return"/ejite/latest-issues/";return"/ejite/";};
document.querySelectorAll("a[href]").forEach(a=>{let n=localRoute(a.getAttribute("href")||"",a.textContent||"");if(n!==a.getAttribute("href"))a.setAttribute("href",n);if(/paperchair/i.test(a.textContent||""))a.href="/ejite/paperchair/";});
const header=document.querySelector(".ejite-header"),t=document.querySelector(".ejite-menu-toggle"),nav=document.querySelector(".ejite-nav");
if(t&&nav){
  const isMobile=()=>window.matchMedia("(max-width: 980px)").matches;
  const setOpen=(open,restoreFocus=false)=>{
    nav.classList.toggle("is-open",open);
    t.classList.toggle("is-open",open);
    t.setAttribute("aria-expanded",String(open));
    t.setAttribute("aria-label",open?"Close journal navigation":"Open journal navigation");
    document.body.classList.toggle("ejite-mobile-menu-open",open);
    if(open&&header)header.classList.remove("is-scroll-hidden");
    if(!open){
      nav.querySelectorAll(".locale-menu").forEach(menu=>{menu.hidden=true;});
      nav.querySelectorAll(".locale-switcher").forEach(switcher=>{
        switcher.classList.remove("is-open");
        const trigger=switcher.querySelector(".locale-trigger");
        if(trigger)trigger.setAttribute("aria-expanded","false");
      });
      if(restoreFocus)t.focus();
    }
  };
  t.setAttribute("aria-label","Open journal navigation");
  t.addEventListener("click",()=>setOpen(!nav.classList.contains("is-open")));
  nav.querySelectorAll("a").forEach(a=>a.addEventListener("click",()=>setOpen(false)));
  document.addEventListener("pointerdown",event=>{
    if(isMobile()&&nav.classList.contains("is-open")&&!nav.contains(event.target)&&!t.contains(event.target))setOpen(false);
  });
  document.addEventListener("keydown",event=>{
    if(event.key==="Escape"&&nav.classList.contains("is-open")){event.preventDefault();setOpen(false,true);}
  });
  window.addEventListener("resize",()=>{if(!isMobile())setOpen(false);});
}
// The journal header follows scroll direction on every screen size.
if(header){
  let lastHeaderScrollY=Math.max(0,window.scrollY||0);
  let headerScrollScheduled=false;
  const revealHeader=()=>header.classList.remove("is-scroll-hidden");
  const updateHeaderVisibility=()=>{
    const currentY=Math.max(0,window.scrollY||0);
    const delta=currentY-lastHeaderScrollY;
    const menuIsOpen=Boolean(nav&&nav.classList.contains("is-open"));
    if(currentY<=88||menuIsOpen){
      revealHeader();
    }else if(delta>6){
      header.classList.add("is-scroll-hidden");
    }else if(delta < -5){
      revealHeader();
    }
    lastHeaderScrollY=currentY;
    headerScrollScheduled=false;
  };
  window.addEventListener("scroll",()=>{
    if(headerScrollScheduled)return;
    headerScrollScheduled=true;
    window.requestAnimationFrame(updateHeaderVisibility);
  },{passive:true});
  header.addEventListener("focusin",revealHeader);
  window.addEventListener("resize",()=>{
    lastHeaderScrollY=Math.max(0,window.scrollY||0);
    revealHeader();
  },{passive:true});
}
document.querySelectorAll(".ejite-brand-copy").forEach(n=>n.remove());let logo=document.querySelector(".ejite-brand img");if(logo){logo.src=brandPath;logo.alt="EJITE journal logo";logo.style.objectFit="contain";}
let ico=document.querySelector('link[rel="icon"]');if(!ico){ico=document.createElement("link");ico.rel="icon";document.head.appendChild(ico);}ico.type="image/png";ico.href=iconPath;
let apple=document.querySelector('link[rel="apple-touch-icon"]');if(!apple){apple=document.createElement("link");apple.rel="apple-touch-icon";document.head.appendChild(apple);}apple.href=iconPath;
["og:image","twitter:image"].forEach(k=>{let m=document.querySelector('meta[property="'+k+'"],meta[name="'+k+'"]');if(!m){m=document.createElement("meta");m.setAttribute(k.startsWith("og:")?"property":"name",k);document.head.appendChild(m);}m.content=new URL(iconPath,location.origin).href;});
let foot=document.querySelector(".ejite-footer-grid>div:first-child");if(foot&&!foot.querySelector(".ejite-footer-logo-link")){let a=document.createElement("a");a.className="ejite-footer-logo-link";a.href="/ejite/";a.setAttribute("aria-label","EJITE home");let im=document.createElement("img");im.className="ejite-footer-logo";im.src=brandPath;im.alt="EJITE journal logo";a.appendChild(im);foot.prepend(a);}
let p=location.pathname.replace(/index\.html$/,"").replace(/\/{2,}/g,"/");document.querySelectorAll(".ejite-nav a[data-path]").forEach(a=>{if(a.dataset.path===p)a.setAttribute("aria-current","page");});
let tr=document.querySelector(".ejite-translate");if(tr)tr.href="https://translate.google.com/translate?sl=auto&tl=no&u="+encodeURIComponent(location.href);
document.querySelectorAll("[data-ejite-year]").forEach(n=>n.textContent=String(new Date().getFullYear()));document.querySelectorAll("img:not([loading])").forEach(im=>{if(!im.closest(".ejite-brand,.ejite-footer-logo-link"))im.loading="lazy";});
  const localeSwitcherScript = document.createElement("script");
  localeSwitcherScript.src = "/assets/js/locale-switcher.js";
  localeSwitcherScript.defer = true;
  document.body.appendChild(localeSwitcherScript);
})();