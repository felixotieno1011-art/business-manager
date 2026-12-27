function make(tag, props = {}, ...kids) {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...kids);
  return e;
}
function groupButton(icon, name, open) {
  const b = make("button");
  b.innerHTML = `${icon}<br>${name}`;
  b.onclick = open;
  return b;
}
function badge(button, count) {
  button.querySelector(".badge")?.remove();
  if (count) button.append(make("span", {className: "badge", textContent: count}));
}
const pick = (attr, key) => document.querySelector(`.grid [${attr}="${key}"]`);

// Manager
const mgrGrid = pick("data-open", "sales").parentElement;
const mgrGroups = [["🧾", "Sales", ["sales", "returns", "stats"]],
  ["📦", "Stock", ["stock", "transfers", "requests", "expiry"]],
  ["💵", "Money", ["cash", "expenses", "reports"]],
  ["👥", "Team", ["team", "news"]]].map(([icon, name, keys]) => {
  const tiles = make("div", {className: "sub"}, ...keys.map(k => pick("data-open", k)));
  $("mgr").append(make("div", {hidden: true}, make("h3", {textContent: `${icon} ${name}`}), tiles));
  $("mgr").lastChild.dataset.panel = "g-" + name;
  return groupButton(icon, name, () => openPanel("g-" + name));
});
mgrGrid.append(...mgrGroups);

// Boss
const bossGrid = pick("data-tile", "shops").parentElement;
const approvals = pick("data-tile", "approvals");
const bossGroups = [["🏪", "Business", ["shops", "products", "stats"]],
  ["👥", "People", ["staff", "notice"]],
  ["⚙️", "System", ["settings", "activity"]]].map(([icon, name, keys]) => {
  const tiles = make("div", {className: "sub"}, ...keys.map(k => pick("data-tile", k)));
  const page = make("div", {hidden: true}, make("h3", {textContent: `${icon} ${name}`}), tiles);
  page.dataset.boss = "g-" + name;
  $("boss").append(page);
  return groupButton(icon, name, () => panel("g-" + name));
});
bossGrid.append(bossGroups[0], bossGroups[1], approvals, bossGroups[2]);

// Seller
const sellGrid = pick("data-go", "pos").parentElement;
const records = make("div", {hidden: true, id: "sellSub"}, make("h3", {textContent: "📁 My records"}),
  make("div", {className: "sub"}, pick("data-go", "history"), $("receiptsBtn"), pick("data-go", "stock")));
$("home").append(records);
const sellMain = (on) => { sellGrid.hidden = !on; records.hidden = on; };
sellGrid.insertBefore(groupButton("📁", "My records", () => {
  if ($("home").hidden) show("home");
  sellMain(false);
}), $("noticesBtn"));
document.querySelectorAll("[data-go]").forEach(b => b.addEventListener("click", () => sellMain(true)));

// Badges
new MutationObserver(() => badge(mgrGroups[0], Number($("sReturns").textContent)))
  .observe($("sReturns"), {childList: true});
new MutationObserver(async () => {
  try {
    let n = (await api("/signups")).length + (await api("/fire-requests")).length;
    for (const s of bossShops)
      for (const kind of ["expenses", "returns"])
        n += (await api(`/shops/${s.id}/${kind}`)).filter(x => x.status === "pending").length;
    badge(approvals, n);
  } catch (e) {}
}).observe($("bSales"), {childList: true});
new MutationObserver(async () => {
  try { badge($("noticesBtn"), (await api("/notices")).filter(x => !x.read).length); } catch (e) {}
}).observe($("today"), {childList: true});

// Back button (phone and on screen)
const views = [...["home", "pos", "list", "mgr", "boss"].map($),
  ...document.querySelectorAll("[data-panel], [data-boss]"), sellGrid, records];
const snapshot = () => views.map(v => v.hidden);
const atHome = () => !$("home").hidden ? !sellGrid.hidden
  : !$("mgr").hidden ? !document.querySelector('[data-panel="home"]').hidden
  : !$("boss").hidden && !document.querySelector('[data-boss="home"]').hidden;
const back = make("button", {textContent: "← Back", hidden: true, onclick: () => history.back()});
$("msg").after(back);
let current = "", started = false;
const watcher = new MutationObserver(() => {
  if (!["home", "pos", "list", "mgr", "boss"].some(id => !$(id).hidden)) return;
  back.hidden = atHome();
  const key = JSON.stringify(snapshot());
  if (key === current) return;
  current = key;
  if (!started) { history.replaceState({exit: true}, ""); started = true; }
  history.pushState({view: snapshot()}, "");
});
views.forEach(v => watcher.observe(v, {attributes: true, attributeFilter: ["hidden"]}));

window.addEventListener("popstate", e => {
  if (!$("login").hidden) return;
  const open = document.querySelector("dialog[open]");
  if (open) { open.close(); history.pushState({view: snapshot()}, ""); return; }
  if (e.state?.exit) {
    $("msg").textContent = "Press back again to leave (you will be logged out)";
    current = "";
    return;
  }
  if (!e.state?.view) return;
  views.forEach((v, i) => v.hidden = e.state.view[i]);
  current = JSON.stringify(e.state.view);
  back.hidden = atHome();
  $("msg").textContent = "";
});
