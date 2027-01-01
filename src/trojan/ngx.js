// Who owns NGX. Portrait decides, exactly as in the original game. If it cannot be reached, the last answer
// from this visit stands, otherwise the answer is no. There is no other way to switch it on.
export const PORTRAIT = "https://thefineline.io/portrait.html";
export const ngx = { owned: false, signedIn: false, status: "checking" };
let known = null, asking = null, timer = 0, tell = () => {};
async function ask() {
  try {
    const res = await fetch("https://thefineline.io/api/entitlement", { credentials: "include" });
    if (!res.ok) return null;
    const d = await res.json();
    return typeof d.ngx === "boolean" ? { owned: d.ngx, signedIn: Boolean(d.signedIn) } : null;
  } catch { return null; }
}
export function checkNgx() {
  return (asking ||= ask().then(a => {
    asking = null;
    if (a) { known = a.owned; ngx.signedIn = a.signedIn; }
    ngx.owned = known === true;
    ngx.status = ngx.owned ? "owned" : a ? (a.signedIn ? "not-owned" : "signed-out") : "error";
    tell();
  }));
}
export function watchNgx(f) {
  tell = f; checkNgx();
  addEventListener("focus", () => { clearTimeout(timer); timer = setTimeout(checkNgx, 300); });
}
