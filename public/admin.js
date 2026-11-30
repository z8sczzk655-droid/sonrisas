(() => {
  const $ = (s) => document.querySelector(s);
  let clave = sessionStorage.getItem("sonrisas-clave") || "";
  let filtro = "proximas";
  let datos = { citas: [], servicios: [] };

  const pad = (n) => String(n).padStart(2, "0");
  const hoy = (() => { const d = new Date(); return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`; })();
  const fecha = (s) => {
    const [y, m, d] = s.split("-").map(Number);
    return new Date(y, m - 1, d).toLocaleDateString("es", { weekday: "short", day: "numeric", month: "short" });
  };

  async function api(url, opts = {}) {
    const r = await fetch(url, { ...opts, headers: { ...(opts.headers || {}), "x-admin-clave": clave } });
    if (r.status === 401) throw new Error("401");
    return r.json();
  }

  async function cargar() {
    try {
      datos = await api("/api/citas");
    } catch (e) {
      sessionStorage.removeItem("sonrisas-clave");
      $("#panel").hidden = true;
      $("#login").hidden = false;
      if (clave) $("#err-clave").textContent = "Clave incorrecta.";
      $("#clave").setAttribute("aria-invalid", "true");
      $("#clave").focus();
      return;
    }
    sessionStorage.setItem("sonrisas-clave", clave);
    $("#login").hidden = true;
    $("#panel").hidden = false;
    pintar();
  }

  function pintar() {
    const lista = filtro === "proximas" ? datos.citas.filter((c) => c.fecha >= hoy && c.estado !== "cancelada") : datos.citas;
    const activas = datos.citas.filter((c) => c.fecha >= hoy && c.estado !== "cancelada").length;
    $("#resumen").textContent = `${activas} ${activas === 1 ? "cita próxima" : "citas próximas"} · ${datos.citas.length} en total`;

    const tbody = $("#filas");
    tbody.innerHTML = "";
    if (!lista.length) {
      tbody.innerHTML = `<tr><td colspan="8" class="empty">No hay citas ${filtro === "proximas" ? "próximas" : "guardadas"} todavía.</td></tr>`;
      return;
    }
    for (const c of lista) {
      const tr = document.createElement("tr");
      tr.className = c.estado;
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
      if (c.estado !== "cancelada") {
        const b = document.createElement("button");
        b.className = "btn-quiet small";
        b.type = "button";
        b.textContent = "Cancelar";
        b.setAttribute("aria-label", `Cancelar la cita de ${c.nombre} el ${fecha(c.fecha)} a las ${c.hora}`);
        b.addEventListener("click", async () => {
          if (!confirm(`¿Cancelar la cita de ${c.nombre} (${fecha(c.fecha)}, ${c.hora})? La hora quedará libre.`)) return;
          await api(`/api/citas/${c.id}/cancelar`, { method: "POST" });
          await cargar();
          $("#resumen").focus?.();
        });
        acc.append(b);
      }
      tr.append(acc);
      tbody.append(tr);
    }
  }

  $("#form-login").addEventListener("submit", (e) => {
    e.preventDefault();
    clave = $("#clave").value.trim();
    $("#err-clave").textContent = "";
    $("#clave").removeAttribute("aria-invalid");
    cargar();
  });

  document.querySelectorAll("[data-f]").forEach((b) =>
    b.addEventListener("click", () => {
      filtro = b.dataset.f;
      document.querySelectorAll("[data-f]").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      pintar();
    })
  );

  $("#salir").addEventListener("click", () => {
    sessionStorage.removeItem("sonrisas-clave");
    clave = "";
    $("#clave").value = "";
    $("#panel").hidden = true;
    $("#login").hidden = false;
    $("#clave").focus();
  });

  if (clave) cargar();
})();
