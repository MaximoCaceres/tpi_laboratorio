const base = location.pathname.startsWith("/panel/") ? location.origin : "http://localhost:8000";
let session = new AbortController();

export function resetSession(token) {
    session.abort();
    session = new AbortController();
    if (token) sessionStorage.setItem("token", token);
    else sessionStorage.removeItem("token");
}

export async function api(path, method = "GET", body) {
    const token = sessionStorage.getItem("token");
    const headers = {};
    const {signal} = session;
    if (token) headers.Authorization = "Bearer " + token;
    if (body !== undefined) headers["Content-Type"] = "application/json";
    const res = await fetch(base + path, {
        headers, method, signal, body: JSON.stringify(body)
    });
    const data = res.status === 204 ? null : await res.json();
    signal.throwIfAborted();
    if (!res.ok) {
        if (res.status === 401 && token) window.dispatchEvent(new Event("expired"));
        const detail = data?.detail;
        const message = Array.isArray(detail)
            ? detail.map(e => e.loc.at(-1) + " · " + e.msg).join(" / ")
            : detail;
        throw new Error(message || "Error HTTP " + res.status);
    }
    return data;
}
