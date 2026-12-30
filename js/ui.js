export const el = id => document.getElementById(id);
export const modal = (id, open) => el(id + "-modal").classList.toggle("show", open);
let timer;

export function notify(message, success = true) {
    clearTimeout(timer);
    const box = el("notification");
    box.textContent = message;
    box.className = "notification show " + (success ? "success" : "error");
    timer = setTimeout(() => box.classList.remove("show"), 4000);
}

export async function run(button, task) {
    if (button?.disabled) return;
    if (button) button.disabled = true;
    try {
        await task();
    } catch (error) {
        if (error.name !== "AbortError") notify(error.message, false);
    } finally {
        if (button) button.disabled = false;
    }
}

export function click(id, task) {
    const node = el(id);
    node.onclick = () => run(node, task);
}

export function table(id, rows, cells, empty = "Sin resultados") {
    const body = el(id);
    const headers = Array.from(body.closest("table").querySelectorAll("th"));
    body.replaceChildren();
    if (!rows.length) {
        const cell = body.insertRow().insertCell();
        cell.colSpan = headers.filter(header => !header.hidden).length;
        cell.textContent = empty;
    }
    for (const row of rows) {
        const tr = body.insertRow();
        cells(row).forEach((value, index) => {
            const header = headers[index];
            if (header.hidden) return;
            const cell = tr.insertCell();
            cell.dataset.label = header.textContent;
            cell.append(value ?? "—");
        });
    }
}

export function badge(text, color) {
    const node = document.createElement("span");
    node.className = "badge badge-" + color;
    node.textContent = text;
    return node;
}

export function actions(...items) {
    const box = document.createElement("div");
    box.className = "action-buttons";
    for (const [type, label, symbol, handler] of items) {
        const button = document.createElement("button");
        button.className = "action-btn " + type + "-btn";
        button.type = "button";
        button.title = label;
        button.setAttribute("aria-label", label);
        button.textContent = symbol;
        button.onclick = () => run(button, handler);
        box.append(button);
    }
    return box;
}

export function options(id, items, label, placeholder) {
    el(id).replaceChildren(new Option(placeholder, ""),
        ...items.map(item => new Option(label(item), String(item.id))));
}
