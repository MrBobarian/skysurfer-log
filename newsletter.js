const root = new URL(".", import.meta.url);
const followPage = new URL("follow.html", root);

const feedNav = [...document.querySelectorAll("nav a")].find(
  link => link.href === new URL("feed.xml", root).href
);
if (feedNav) {
  feedNav.href = followPage.href;
  feedNav.textContent = "Follow along";
  feedNav.removeAttribute("aria-label");
}

const archiveGrid = document.querySelector(".archive .grid");
if (archiveGrid) {
  const stylesheet = document.createElement("link");
  stylesheet.rel = "stylesheet";
  stylesheet.href = new URL("newsletter.css?v=9", root).href;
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
