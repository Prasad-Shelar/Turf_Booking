const read = () => JSON.parse(localStorage.getItem("tokens") || "null");
export const saveTokens = (t) => localStorage.setItem("tokens", JSON.stringify(t));
export const clearTokens = () => localStorage.removeItem("tokens");
export const hasTokens = () => !!read();

export async function api(path, body, retry = true) {
  const tokens = read();
  const res = await fetch("/api/" + path, {
    method: body ? "POST" : "GET",
    headers: {
      "Content-Type": "application/json",
      ...(tokens && { Authorization: "Bearer " + tokens.access }),
    },
    body: body && JSON.stringify(body),
  });
  // Access tokens expire quickly: refresh once, then retry.
  if (res.status === 401 && tokens && retry) {
    const r = await fetch("/api/token/refresh/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh: tokens.refresh }),
    });
    if (r.ok) saveTokens({ ...tokens, ...(await r.json()) });
    else clearTokens();
    return api(path, body, false);
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(Object.values(data).flat().join(" ") || "Something went wrong.");
  return data;
}
