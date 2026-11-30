// Set this to the public form endpoint supplied by the newsletter provider.
const signup = {
  action: "https://buttondown.com/api/emails/embed-subscribe/skriver",
  fields: { embed: "1" },
};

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

const mount = document.querySelector("[data-newsletter]");
const archiveGrid = document.querySelector(".archive .grid");
if (mount || archiveGrid) {
  const stylesheet = document.createElement("link");
  stylesheet.rel = "stylesheet";
  stylesheet.href = new URL("newsletter.css?v=3", root).href;
  document.head.append(stylesheet);

  const panel = document.createElement("section");
  panel.className = mount ? "newsletter" : "newsletter newsletter--compact";
  panel.setAttribute("aria-labelledby", "newsletter-title");
  panel.innerHTML = `
    <h2 id="newsletter-title">Devlog by email</h2>
    ${mount ? "<p>One email per new post. Unsubscribe any time.</p>" : ""}
    <form method="post" aria-describedby="newsletter-status">
      <label for="newsletter-email">Email address</label>
      <div class="newsletter-controls">
        <input id="newsletter-email" type="email" name="email" autocomplete="email"${mount ? "" : ' placeholder="Email address"'} required>
        <button type="submit">Subscribe</button>
      </div>
    </form>
    <p class="newsletter-status" id="newsletter-status"></p>
  `;

  const form = panel.querySelector("form");
  const status = panel.querySelector("#newsletter-status");
  if (signup.action) {
    form.action = signup.action;
    for (const [name, value] of Object.entries(signup.fields)) {
      const field = document.createElement("input");
      field.type = "hidden";
      field.name = name;
      field.value = value;
      form.append(field);
    }
    status.textContent = mount ? "Confirm your address using the link in your inbox." : "Confirm by email.";
  } else {
    form.querySelectorAll("input, button").forEach(control => { control.disabled = true; });
    status.textContent = "Email signup is not open yet.";
  }

  if (mount) mount.append(panel);
  else {
    const cards = archiveGrid.querySelectorAll(":scope > .card");
    const precedingCard = cards[Math.min(cards.length, 3) - 1];
    if (precedingCard) precedingCard.after(panel);
    else archiveGrid.append(panel);
  }
}
