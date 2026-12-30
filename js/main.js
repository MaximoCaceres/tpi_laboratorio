import {api, resetSession} from "./api.js";
import {el, table, click, modal, run, notify} from "./ui.js";
import {checkPasswordStrength, checkPasswordMatch} from "./password.js";
import {setupCatalog, loadBooks, loadCategories} from "./catalog.js";
import {setupLoans, loadLoans} from "./loans.js";

const ctx = {
    admin: false,
    async saved(message) {
        try {
            await refresh();
            notify(message);
        } catch (e) {
            if (e.name !== "AbortError") notify(message + ". Actualizá el panel para ver los cambios.", false);
        }
    }
};

async function stats() {
    if (!ctx.admin) return;
    const {estadisticas:s} = await api("/dashboard/estadisticas");
    el("libros-count").textContent = s.total_libros;
    el("usuarios-count").textContent = s.total_usuarios;
    el("prestamos-count").textContent = s.prestamos_activos;
    const cat = s.categoria_mas_popular;
    el("categoria-popular").textContent = cat.prestamos ? cat.nombre + " (" + cat.prestamos + ")" : "Sin préstamos";
}

function refresh() {
    return Promise.all([loadBooks(ctx), loadCategories(ctx), loadLoans(ctx), stats()]);
}

async function start(user) {
    ctx.admin = user.rol === "bibliotecario";
    document.body.classList.toggle("admin-mode", ctx.admin);
    document.querySelectorAll(".admin-only").forEach(node => {
        node.hidden = !ctx.admin;
    });
    document.querySelectorAll("[data-client][data-admin]").forEach(node => {
        node.textContent = ctx.admin ? node.dataset.admin : node.dataset.client;
    });
    el("user-name").textContent = user.nombre;
    el("user-role").textContent = ctx.admin ? "Bibliotecario" : "Cliente";
    el("user-avatar").textContent = user.nombre.split(/\s+/).map(n => n[0]).join("").slice(0,2).toUpperCase();
    modal("login", false);
    el("app-container").style.display = el("app-header").style.display = "block";
    await refresh();
}

function logout() {
    resetSession();
    location.reload();
}

function registerMode(active) {
    el("login-container").style.display = active ? "none" : "block";
    el("register-container").style.display = active ? "block" : "none";
}

click("logout-btn", logout);
window.addEventListener("expired", logout);
click("show-register", () => registerMode(true));
click("show-login", () => registerMode(false));
el("register-password").oninput = e => { checkPasswordStrength(e.target.value); checkPasswordMatch(); };
el("register-confirm-password").oninput = checkPasswordMatch;
for (const name of ["login","register"]) {
    const form = el(name + "-form");
    form.onsubmit = event => {
        event.preventDefault();
        run(form.querySelector('[type="submit"]'), async () => {
            const email = el(name + "-email").value.trim();
            const password = el(name + "-password").value;
            if (name === "register") {
                if (password !== el("register-confirm-password").value) throw new Error("Las contraseñas no coinciden");
                await api("/auth/register", "POST", {nombre:el("register-name").value, email, password});
                form.reset();
                checkPasswordStrength(""); checkPasswordMatch();
                registerMode(false);
                el("login-email").value = email;
                notify("Cuenta creada. Iniciá sesión.");
            } else {
                const data = await api("/auth/login", "POST", {email, password});
                form.reset();
                checkPasswordStrength(""); checkPasswordMatch();
                resetSession(data.access_token);
                await start(data.user);
            }
        });
    };
}

for (const name of ["category","book","users","books","loan"]) {
    const close = () => modal(name === "loan" ? "new-loan" : name, false);
    click("close-" + name + "-modal", close);
    if (el("cancel-" + name + "-btn")) click("cancel-" + name + "-btn", close);
}
click("refresh-btn", refresh);
click("menu-stats", () => document.querySelector(".stats-container").scrollIntoView({block:"center"}));
click("menu-users", async () => {
    const users = await api("/usuarios/");
    table("users-list-body", users, u => [u.nombre, u.email, u.rol]);
    modal("users", true);
});
setupCatalog(ctx);
setupLoans(ctx);
modal("login", true);
if (sessionStorage.getItem("token")) run(null, async () => start(await api("/usuarios/me")));
