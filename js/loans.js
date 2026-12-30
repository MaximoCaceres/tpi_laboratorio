import {api} from "./api.js";
import {el, table, actions, badge, click, modal, options, run} from "./ui.js";

export async function loadLoans(ctx) {
    const loans = await api(ctx.admin ? "/prestamos/activos" : "/prestamos/mis-prestamos/activos");
    table("loans-table-body", loans, loan => {
        const due = new Date(loan.fecha_devolucion_esperada);
        const days = Math.ceil((Date.now() - due.getTime()) / 86400000);
        const status = days > 0 ? badge("Retrasado (" + days + " días)", "danger") : badge("Activo","warning");
        return [loan.libro.titulo, loan.usuario.nombre, new Date(loan.fecha_prestamo).toLocaleDateString(),
            due.toLocaleDateString(), status, actions(
                ["return", "Devolver libro", "↩", async () => {
                    if (!confirm("¿Confirmar la devolución de " + loan.libro.titulo + "?")) return;
                    await api("/prestamos/" + loan.id + "/devolver", "PATCH");
                    await ctx.saved("Devolución registrada");
                }],
                ["view", "Ver detalle", "ⓘ", () => alert([loan.libro.titulo, loan.libro.autor,
                    loan.usuario.nombre, "Vence el " + due.toLocaleString()].join("\n"))]
            )];
    }, "No hay préstamos activos");
}

export function setupLoans(ctx) {
    click("menu-loans", () => el("add-loan-btn").scrollIntoView({block:"center"}));
    click("add-loan-btn", async () => {
        const [books, users] = await Promise.all([api("/libros/disponibles"),
            ctx.admin ? api("/usuarios/") : []]);
        options("loan-book-id", books, b => b.titulo + " · " + b.autor + " · " + b.isbn, "Seleccione un libro");
        options("loan-user-id", users, u => u.nombre + " · " + u.email, "Seleccione un usuario");
        el("loan-user-group").style.display = ctx.admin ? "block" : "none";
        el("loan-user-id").required = ctx.admin;
        modal("new-loan", true);
    });
    el("new-loan-form").onsubmit = event => {
        event.preventDefault();
        run(event.currentTarget.querySelector('[type="submit"]'), async () => {
            const data = {libro_id:Number(el("loan-book-id").value)};
            if (ctx.admin) data.usuario_id = Number(el("loan-user-id").value);
            await api("/prestamos/", "POST", data);
            modal("new-loan", false);
            await ctx.saved("Préstamo registrado");
        });
    };
}
