async function askStock(item) {
  const quantity = Number(prompt(`How many ${item.name} do you need?`));
  if (!quantity) return;
  try {
    await api(`/shops/${shop.id}/requests`, {product_id: item.product_id, quantity});
    alert("Request sent");
  } catch (e) { alert(e.message); }
}
$("passBtn").onclick = () => $("passBox").showModal();
$("pwCancel").onclick = () => $("passBox").close();
$("pwSave").onclick = async () => {
  if ($("pwNew").value !== $("pwAgain").value) return alert("The new passwords don't match");
  if ($("pwNew").value.length < 12) return alert("Use at least 12 characters");
  try {
    tokens = await api("/me/password", {current_password: $("pwOld").value, new_password: $("pwNew").value});
    ["pwOld", "pwNew", "pwAgain"].forEach(f => $(f).value = "");
    $("passBox").close();
    alert("Password changed");
  } catch (e) { alert(e.message); }
};
$("imBtn").onclick = () => act(async () => {
  await api("/products/import", {csv: $("imText").value});
  $("imText").value = "";
}, "Import these products?");
