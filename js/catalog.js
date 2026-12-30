import {api} from "./api.js";
import {el, modal, table, badge, actions, options, click} from "./ui.js";

const fields = {
    book: {titulo:"libro-titulo", autor:"libro-autor", isbn:"libro-isbn",
           editorial:"libro-editorial", categoria_id:"libro-categoria"},
    category: {nombre:"categoria-nombre", descripcion:"categoria-descripcion"}
};
const paths = {book:"/libros/", category:"/categorias/"};
let searchVersion = 0;

function open(type, item) {
    const title = type === "book" ? "libro" : "categoría";
    el("modal-" + type + "-title").textContent = (item ? "Editar " : "Agregar ") + title;
    el(type + "-modal").dataset.id = item?.id ?? "";
    for (const [key, id] of Object.entries(fields[type])) el(id).value = item?.[key] ?? "";
    modal(type, true);
}

function controls(type, item, ctx) {
    if (!ctx.admin) return "";
    return actions(["edit", "Editar", "✎", () => open(type, item)],
        ["delete", "Eliminar", "×", async () => {
            if (!confirm("¿Eliminar " + (item.titulo ?? item.nombre) + "?")) return;
            await api(paths[type] + item.id, "DELETE");
            await ctx.saved("Registro eliminado correctamente");
        }]);
}

export async function loadBooks(ctx) {
    const version = ++searchVersion;
    const query = el("book-search").value.trim();
    const books = query
        ? await api("/libros/buscar", "POST", {query, tipo:el("search-type").value})
        : await api("/libros/");
    if (version !== searchVersion) return;
    table("books-table-body", books, b => [b.titulo, b.autor, b.isbn, b.categoria.nombre,
        b.disponible ? badge("Disponible", "success") : badge("Prestado", "warning"),
        controls("book", b, ctx)]);
}

export async function loadCategories(ctx) {
    const cats = await api("/categorias/");
    options("libro-categoria", cats, c => c.nombre, "Elegí una categoría");
    table("categories-table-body", cats, c => [c.nombre, c.descripcion || "Sin descripción",
        controls("category", c, ctx)]);
}

export function setupCatalog(ctx) {
    click("search-btn", () => loadBooks(ctx));
    el("book-search").onkeydown = e => { if (e.key === "Enter") el("search-btn").click(); };
    click("menu-books", () => el("book-search").scrollIntoView({block:"center"}));
    click("menu-available", async () => {
        const books = await api("/libros/disponibles");
        table("available-books-body", books, b => [b.titulo,b.autor,b.isbn,b.categoria.nombre]);
        modal("books", true);
    });
    for (const type of Object.keys(fields)) {
        click("add-" + type + "-btn", () => open(type));
        click("save-" + type + "-btn", async () => {
            const id = el(type + "-modal").dataset.id;
            const data = {};
            for (const [key, field] of Object.entries(fields[type])) data[key] = el(field).value.trim();
            if (type === "book") data.categoria_id = Number(data.categoria_id);
            await api(paths[type] + id, id ? "PUT" : "POST", data);
            modal(type, false);
            await ctx.saved("Cambios guardados");
        });
    }
}
