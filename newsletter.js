const root = new URL(".", import.meta.url);
const followPage = new URL("follow.html", root);

const navigation = document.querySelector('nav[aria-label="Main navigation"]');
const links = [...(navigation?.querySelectorAll("a") ?? [])];
const feedNav = links.find(
  link => link.href === new URL("feed.xml", root).href
);
if (feedNav) {
  feedNav.href = followPage.href;
  feedNav.textContent = "Follow along";
  feedNav.removeAttribute("aria-label");
}

const followLink = links.find(link => link.href === followPage.href);
const developerLink = links.find(link => link.href === new URL("developer.html", root).href);
if (followLink && developerLink && followLink.nextElementSibling !== developerLink) {
  followLink.after(developerLink);
}

// Generated posts can still arrive with the publisher's older navigation.
const path = window.location.pathname;
const inPost = path.startsWith(new URL("posts/", root).pathname);
const currentPath = inPost || path === root.pathname ? new URL("index.html", root).pathname : path;
for (const link of links) {
  if (new URL(link.href).pathname === currentPath) {
    link.setAttribute("aria-current", inPost ? "location" : "page");
  } else {
    link.removeAttribute("aria-current");
  }
}

const archiveGrid = document.querySelector(".archive .grid");
if (archiveGrid) {
  const stylesheet = document.createElement("link");
  stylesheet.rel = "stylesheet";
  stylesheet.href = new URL("newsletter.css?v=10", root).href;
  document.head.append(stylesheet);

  const panel = document.createElement("section");
  panel.className = "newsletter";
  panel.setAttribute("aria-labelledby", "newsletter-title");
  panel.innerHTML = `
      <h2 id="newsletter-title">Devlog by email</h2>
      <div class="newsletter-embed">
        <iframe
          src="https://buttondown.com/emilskriver?as_embed=true"
          title="Subscribe to the SkySurfer devlog"
          width="100%"
          height="220"
          loading="lazy"
        ></iframe>
      </div>
      <p><a href="https://buttondown.com/emilskriver">Open signup in Buttondown</a></p>
  `;

  const cards = archiveGrid.querySelectorAll(":scope > .card");
  const precedingCard = cards[Math.min(cards.length, 3) - 1];
  if (precedingCard) precedingCard.after(panel);
  else archiveGrid.append(panel);
}
