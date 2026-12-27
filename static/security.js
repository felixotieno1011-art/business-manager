const el = (tag, props) => Object.assign(document.createElement(tag), props);
const input = (placeholder, type = "text") => el("input", {placeholder, type});
function action(text, work) {
  const b = el("button", {className: "wide", textContent: text});
  b.onclick = async () => { try { await work(); } catch (e) { alert(e.message); } };
  return b;
}

const rName = input("Boss username"), rCode = input("Recovery code"), rPass = input("New password (12+)", "password");
const box = el("dialog", {});
box.append(el("h3", {textContent: "Forgot password?"}),
  el("p", {textContent: "Staff: ask your boss to reset it. Boss: use a recovery code."}),
  rName, rCode, rPass,
  action("Reset password", async () => {
    tokens = null;
    const r = await api("/recover", {username: rName.value, code: rCode.value, new_password: rPass.value});
    rCode.value = rPass.value = "";
    box.close();
    alert(r.message);
  }),
  action("Close", async () => box.close()));
document.body.append(box);
const link = el("button", {className: "wide", textContent: "Forgot password?"});
link.style.cssText = "background:none;color:var(--blue)";
link.onclick = () => box.showModal();
$("login").append(link);

const pass = input("Your password", "password"), code = input("6-digit code");
const state = el("p", {}), help = el("div", {}), codes = el("textarea", {readOnly: true, rows: 9, hidden: true});
codes.style.width = "100%";
async function refresh() {
  state.textContent = "Two-step is " + ((await api("/me/2fa")).enabled ? "ON" : "OFF");
}
document.querySelector('[data-boss="settings"]').append(
  el("h3", {textContent: "🔐 Security"}), state, pass,
  action("1. Set up two-step", async () => {
    const {secret} = await api("/me/2fa/setup", {password: pass.value});
    const open = el("a", {textContent: "Tap to open your authenticator app",
      href: `otpauth://totp/BusinessManager?secret=${secret}&issuer=BusinessManager`});
    help.replaceChildren(open, el("p", {textContent: "Or type this key into it: " + secret}));
  }),
  help, code,
  action("2. Turn on with code", async () => {
    tokens = await api("/me/2fa/enable", {code: code.value.trim()});
    code.value = "";
    help.replaceChildren();
    await refresh();
  }),
  action("Turn off (password and code)", async () => {
    await api("/me/2fa/disable", {password: pass.value, code: code.value.trim()});
    code.value = "";
    await refresh();
  }),
  action("Get new recovery codes", async () => {
    const r = await api("/me/recovery-codes", {password: pass.value});
    codes.value = "Write these down. Each works once.\n" + r.codes.join("\n");
    codes.hidden = false;
  }),
  codes);
document.querySelector('[data-tile="settings"]').addEventListener("click", () => {
  codes.hidden = true;
  codes.value = pass.value = "";
  help.replaceChildren();
  refresh().catch(() => {});
});
