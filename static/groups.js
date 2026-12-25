const openGroups = new Set();
const plainDraw = draw;
draw = function () {
  plainDraw();
  const box = $("products"), groups = new Map(), out = [];
  for (const line of [...box.children]) {
    const item = items.find(i => line.textContent.startsWith(`${i.name} · KES `));
    const name = item && groupOf[item.product_id];
    if (!name) { out.push(line); continue; }
    if (!groups.has(name)) {
      const d = document.createElement("details");
      const title = document.createElement("summary");
      title.textContent = "📂 " + name;
      title.className = "row";
      d.append(title);
      d.open = openGroups.has(name) || !!$("search").value;
      title.onclick = () => d.open ? openGroups.delete(name) : openGroups.add(name);
      groups.set(name, d);
      out.push(d);
    }
    groups.get(name).append(line);
  }
  box.replaceChildren(...out);
};
$("search").oninput = () => draw();

function setGroup(p) {
  const group = prompt(`Group for ${p.name}, e.g. Sugar (leave empty to remove)`);
  if (group !== null) act(() => api(`/products/${p.id}/group`, {group: group.trim()}, true, "PUT"));
}
