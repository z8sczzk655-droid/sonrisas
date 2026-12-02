(() => {
  const $ = (s) => document.querySelector(s);
  const CLAVE_DEMO = "demo";
  let clave = sessionStorage.getItem("sonrisas-clave") || "";
  let filtro = "proximas";
  let busqueda = "";
  let datos = { citas: [], servicios: [] };

  const pad = (n) => String(n).padStart(2, "0");
  const hoy = (() => { const d = new Date(); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; })();
  const pesos = new Intl.NumberFormat("es-MX", { style: "currency", currency: "MXN", maximumFractionDigits: 0 });
  const desdeISO = (s) => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); };
  const fecha = (s) => desdeISO(s).toLocaleDateString("es", { weekday: "short", day: "numeric", month: "short" });
  const sinAcentos = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

  async function api(url, opts = {}) {
    const r = await fetch(url, { ...opts, headers: { ...(opts.headers || {}), "x-admin-clave": clave } });
    if (r.status === 401) throw new Error("401");
    if (!r.ok) throw new Error(String(r.status));
    return r.json();
  }

  function mostrarLogin(error) {
    sessionStorage.removeItem("sonrisas-clave");
    $("#panel").hidden = true;
    $("#salir").hidden = true;
    $("#login").hidden = false;
    $("#err-clave").textContent = error || "";
    if (error) $("#clave").setAttribute("aria-invalid", "true");
  }

  async function cargar() {
    let stats;
    try {
      [datos, stats] = await Promise.all([api("/api/citas"), api("/api/estadisticas")]);
    } catch (e) {
      mostrarLogin(e.message === "401" ? (clave && clave !== CLAVE_DEMO ? "Clave incorrecta." : "") : "No pudimos conectar con la base de datos.");
      if (e.message === "401" && clave !== CLAVE_DEMO) $("#clave").focus();
      return;
    }
    sessionStorage.setItem("sonrisas-clave", clave);
    $("#login").hidden = true;
    $("#panel").hidden = false;
    $("#salir").hidden = false;
    pintarStats(stats);
    pintar();
  }

  function pintarStats(s) {
    $("#k-hoy").textContent = s.hoy;
    $("#k-proximas").textContent = s.proximas;
    $("#k-canceladas").textContent = s.canceladas;
    $("#k-ingresos").textContent = pesos.format(s.ingresosProximosMxn);
    $("#motor").textContent = s.motor;
    $("#sql").textContent = s.sql;

    const maxDia = Math.max(1, ...s.porDia.map((d) => d.citas));
    const cols = $("#por-dia");
    cols.innerHTML = "";
    cols.setAttribute("aria-label", s.porDia.map((d) => `${fecha(d.fecha)}: ${d.citas}`).join(", "));
    s.porDia.forEach((d, i) => {
      const col = document.createElement("div");
      col.className = "col" + (i === 0 ? " hoy" : "");
      col.innerHTML = `<b></b><div class="bar"></div><span></span>`;
      col.querySelector("b").textContent = d.citas;
      col.querySelector(".bar").style.height = `${(d.citas / maxDia) * 100}%`;
      col.querySelector("span").textContent = i === 0 ? "Hoy" : desdeISO(d.fecha).toLocaleDateString("es", { weekday: "short" }).replace(".", "");
      cols.append(col);
    });

    const maxServ = Math.max(1, ...s.porServicio.map((x) => x.citas));
    const filas = $("#por-servicio");
    filas.innerHTML = "";
    for (const x of s.porServicio) {
      const li = document.createElement("li");
      li.innerHTML = `<span></span><div class="track"><div class="fill"></div></div><b></b>`;
      li.querySelector("span").textContent = x.nombre;
      li.querySelector(".fill").style.width = `${(x.citas / maxServ) * 100}%`;
      li.querySelector("b").textContent = x.citas;
      filas.append(li);
    }
  }

  function pintar() {
    const activas = datos.citas.filter((c) => c.fecha >= hoy && c.estado !== "cancelada");
    let lista = filtro === "proximas" ? activas : [...datos.citas].reverse();
    if (busqueda) lista = lista.filter((c) => sinAcentos(`${c.nombre} ${c.telefono} ${c.email}`).includes(busqueda));
    $("#resumen").textContent = `${activas.length} ${activas.length === 1 ? "cita próxima" : "citas próximas"} · ${datos.citas.length} en la base de datos`;

    const tbody = $("#filas");
    tbody.innerHTML = "";
    if (!lista.length) {
      tbody.innerHTML = `<tr><td colspan="8" class="empty"></td></tr>`;
      tbody.querySelector("td").textContent = busqueda ? "Ningún paciente coincide con la búsqueda." : `No hay citas ${filtro === "proximas" ? "próximas" : "guardadas"} todavía.`;
      return;
    }
    for (const c of lista) {
      const tr = document.createElement("tr");
      tr.className = c.estado + (c.creada.slice(0, 10) === hoy ? " nueva" : "");
      if (tr.classList.contains("nueva")) tr.title = "Creada hoy";
      const servicio = datos.servicios.find((s) => s.id === c.servicio)?.nombre || c.servicio;
      const celdas = [
        [fecha(c.fecha), "nowrap"], [c.hora, "nowrap"], [c.nombre], [[c.telefono, c.email].filter(Boolean).join("\n")],
        [servicio], [c.nota || "—", "nota"],
      ];
      for (const [txt, cls] of celdas) {
        const td = document.createElement("td");
        if (cls) td.className = cls;
        td.style.whiteSpace = cls === "nowrap" ? "nowrap" : "pre-line";
        td.textContent = txt;
        tr.append(td);
      }
      const est = document.createElement("td");
      est.innerHTML = `<span class="badge ${c.estado}"></span>`;
      est.firstChild.textContent = c.estado === "cancelada" ? "Cancelada" : "Confirmada";
      tr.append(est);

      const acc = document.createElement("td");
      if (c.estado !== "cancelada" && c.fecha >= hoy) {
        const b = document.createElement("button");
        b.className = "btn-quiet small";
        b.type = "button";
        b.textContent = "Cancelar";
        b.setAttribute("aria-label", `Cancelar la cita de ${c.nombre} el ${fecha(c.fecha)} a las ${c.hora}`);
        b.addEventListener("click", async () => {
          if (!confirm(`¿Cancelar la cita de ${c.nombre} (${fecha(c.fecha)}, ${c.hora})? La hora quedará libre.`)) return;
          try {
            await api(`/api/citas/${c.id}/cancelar`, { method: "POST" });
            aviso("Cita cancelada. La hora vuelve a estar libre.");
          } catch {
            aviso("No pudimos cancelar la cita. Intenta de nuevo.");
          }
          await cargar();
        });
        acc.append(b);
      }
      tr.append(acc);
      tbody.append(tr);
    }
  }

  function aviso(texto) {
    document.querySelector(".toast")?.remove();
    const t = document.createElement("div");
    t.className = "toast";
    t.setAttribute("role", "status");
    t.textContent = texto;
    document.body.append(t);
    setTimeout(() => t.remove(), 3200);
  }

  $("#entrar-demo").addEventListener("click", () => {
    clave = CLAVE_DEMO;
    cargar();
  });

  $("#form-login").addEventListener("submit", (e) => {
    e.preventDefault();
    clave = $("#clave").value.trim();
    $("#err-clave").textContent = "";
    $("#clave").removeAttribute("aria-invalid");
    cargar();
  });

  $("#restablecer").addEventListener("click", async () => {
    if (!confirm("¿Restablecer la demo? Se borran las citas creadas o canceladas y vuelven los datos de ejemplo.")) return;
    const b = $("#restablecer");
    b.disabled = true;
    b.textContent = "Restableciendo…";
    try {
      await api("/api/demo/restablecer", { method: "POST" });
      aviso("Listo: la demo volvió a sus datos de ejemplo.");
    } catch {
      aviso("No pudimos restablecer la demo. Intenta de nuevo.");
    }
    b.disabled = false;
    b.textContent = "Restablecer demo";
    await cargar();
  });

  $("#buscar").addEventListener("input", (e) => {
    busqueda = sinAcentos(e.target.value.trim());
    pintar();
  });

  document.querySelectorAll("[data-f]").forEach((b) =>
    b.addEventListener("click", () => {
      filtro = b.dataset.f;
      document.querySelectorAll("[data-f]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      pintar();
    })
  );

  $("#salir").addEventListener("click", () => {
    clave = "";
    $("#clave").value = "";
    mostrarLogin();
    $("#entrar-demo").focus();
  });

  if (clave) cargar();
})();
