(() => {
  const $ = (s, el = document) => el.querySelector(s);
  const DIAS = ["Dom", "Lun", "Mar", "Mié", "Jue", "Vie", "Sáb"];
  const ICONOS = {
    valoracion: '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
    limpieza: '<path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1"/>',
    ortodoncia: '<rect x="3" y="9" width="18" height="6" rx="2"/><path d="M8 9v6M12 9v6M16 9v6"/>',
    blanqueamiento: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8Z"/>',
    infantil: '<circle cx="12" cy="12" r="9"/><path d="M8.5 14c.9 1.3 2.1 2 3.5 2s2.6-.7 3.5-2M9 9.5h.01M15 9.5h.01"/>',
    urgencia: '<path d="M12 9v4M12 17h.01"/><path d="M10.3 3.9 2.4 17.5A2 2 0 0 0 4.1 20.5h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/>',
  };
  const icono = (id) =>
    `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONOS[id] || '<circle cx="12" cy="12" r="8"/>'}</svg>`;

  const pesos = new Intl.NumberFormat("es-MX", { style: "currency", currency: "MXN", maximumFractionDigits: 0 });
  const pad = (n) => String(n).padStart(2, "0");
  const iso = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const desdeISO = (s) => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); };

  function fechaLarga(s) {
    return desdeISO(s).toLocaleDateString("es", { weekday: "long", day: "numeric", month: "long" });
  }
  function fechaCorta(s) {
    const hoy = clinica?.hoy ? desdeISO(clinica.hoy) : new Date(new Date().setHours(0, 0, 0, 0));
    const dif = Math.round((desdeISO(s) - hoy) / 86400000);
    if (dif === 0) return "Hoy";
    if (dif === 1) return "Mañana";
    const t = desdeISO(s).toLocaleDateString("es", { weekday: "short", day: "numeric", month: "short" });
    return t.charAt(0).toUpperCase() + t.slice(1);
  }

  function resumirHorario(horario) {
    const orden = [1, 2, 3, 4, 5, 6, 0];
    const grupos = [];
    for (const d of orden) {
      const r = horario[d];
      const clave = r ? r.join("–") : "cerrado";
      const ultimo = grupos[grupos.length - 1];
      if (ultimo && ultimo.clave === clave) ultimo.fin = d;
      else grupos.push({ clave, ini: d, fin: d });
    }
    return grupos.map((g) => ({
      dias: g.ini === g.fin ? DIAS[g.ini] : `${DIAS[g.ini]}–${DIAS[g.fin]}`,
      horas: g.clave,
    }));
  }

  // ─── Estado ────────────────────────────────────────────────
  let clinica = null;
  const form = $("#form-cita");
  const card = $("#form-card");
  const formHTML = card.innerHTML;

  async function cargarClinica() {
    try {
      const r = await fetch("/api/clinica");
      if (!r.ok) throw new Error(r.status);
      clinica = await r.json();
    } catch {
      $("#proxima").textContent = "Sin conexión";
      return;
    }

    const lista = $("#lista-servicios");
    lista.innerHTML = clinica.servicios
      .map((s) => `<li><span class="ico">${icono(s.id)}</span><h3></h3><p></p><div class="meta"><span></span><strong></strong></div></li>`)
      .join("");
    lista.removeAttribute("aria-busy");
    [...lista.children].forEach((li, i) => {
      const s = clinica.servicios[i];
      $("h3", li).textContent = s.nombre;
      $("p", li).textContent = s.descripcion;
      $(".meta span", li).textContent = `${s.duracion_min} min`;
      $(".meta strong", li).textContent = `${pesos.format(s.precio_mxn)} MXN`;
    });

    $("#lista-equipo").innerHTML = clinica.dentistas
      .map((d, i) => `<li><div class="avatar c${i % 4}" aria-hidden="true"></div><h3></h3><p class="esp"></p><p class="bio"></p><span class="years"></span></li>`)
      .join("");
    [...$("#lista-equipo").children].forEach((li, i) => {
      const d = clinica.dentistas[i];
      $(".avatar", li).textContent = d.nombre.replace(/^Dra?\.\s*/, "").split(" ").map((p) => p[0]).join("").slice(0, 2);
      $("h3", li).textContent = d.nombre;
      $(".esp", li).textContent = d.especialidad;
      $(".bio", li).textContent = d.bio;
      $(".years", li).textContent = `${d.anios_experiencia} años de experiencia`;
    });

    const grupos = resumirHorario(clinica.horario);
    const resumen = $("#horario-resumen");
    resumen.textContent = "";
    grupos.forEach((g, i) => {
      const s = document.createElement("span");
      s.style.whiteSpace = "nowrap";
      s.textContent = `${g.dias} ${g.horas}`;
      resumen.append(...(i ? [" · ", s] : [s]));
    });
    $("#horario-detalle").innerHTML = grupos.map(() => "<div></div>").join("");
    [...$("#horario-detalle").children].forEach((el, i) => (el.textContent = `${grupos[i].dias}: ${grupos[i].horas}`));

    pintarProxima();
    prepararFormulario();
  }

  function pintarProxima() {
    const el = $("#proxima");
    const p = clinica.proxima;
    if (!p) { el.textContent = "Sin horas en los próximos días"; return; }
    el.innerHTML = "";
    el.append(`${fechaCorta(p.fecha)}, ${p.hora}`);
    const btn = document.createElement("a");
    btn.href = "#agendar";
    btn.className = "btn-quiet small";
    btn.style.cssText = "display:block;font-family:var(--font-body);font-size:.9375rem;margin-top:6px";
    btn.textContent = "Reservar esta hora →";
    btn.addEventListener("click", () => preseleccionar(p.fecha, p.hora));
    el.append(btn);
  }

  // ─── Formulario ────────────────────────────────────────────
  function prepararFormulario() {
    const f = $("#form-cita");
    const sel = $("#servicio", f);
    for (const s of clinica.servicios) sel.add(new Option(s.nombre, s.id));

    const hoy = clinica.hoy ? desdeISO(clinica.hoy) : new Date();
    const max = new Date(hoy); max.setDate(max.getDate() + clinica.diasAdelante);
    $("#fecha", f).min = iso(hoy);
    $("#fecha", f).max = iso(max);

    $("#fecha", f).addEventListener("change", (e) => cargarHoras(e.target.value));
    f.addEventListener("input", (e) => limpiarError(e.target.name));
    f.addEventListener("change", (e) => limpiarError(e.target.name));
    f.addEventListener("submit", enviar);
  }

  async function preseleccionar(fecha, hora) {
    const f = $("#form-cita");
    if (!f) return;
    $("#fecha", f).value = fecha;
    await cargarHoras(fecha, hora);
    setTimeout(() => $("#servicio", f).focus({ preventScroll: true }), 400);
  }

  async function cargarHoras(fecha, preseleccion) {
    const cont = $("#slots");
    limpiarError("hora");
    if (!fecha) { cont.innerHTML = '<p class="slots-empty">Elige una fecha para ver las horas libres.</p>'; return; }
    cont.innerHTML = '<p class="slots-empty">Buscando horas…</p>';
    let horas = [];
    try {
      const r = await fetch(`/api/disponibilidad?fecha=${encodeURIComponent(fecha)}`);
      if (!r.ok) throw new Error(r.status);
      horas = (await r.json()).horas || [];
    } catch {
      cont.innerHTML = '<p class="slots-empty">No pudimos cargar las horas. Intenta de nuevo.</p>';
      return;
    }
    if (!horas.length) {
      const d = desdeISO(fecha).getDay();
      cont.innerHTML = `<p class="slots-empty">${clinica.horario[d] ? "No quedan horas libres ese día." : "Ese día la clínica está cerrada."} Prueba con otra fecha.</p>`;
      return;
    }
    cont.innerHTML = horas
      .map((h) => `<label class="slot"><input type="radio" name="hora" value="${h}"${h === preseleccion ? " checked" : ""}><span>${h}</span></label>`)
      .join("");
  }

  function limpiarError(nombre) {
    if (!nombre) return;
    const err = document.getElementById(`err-${nombre}`);
    if (err) err.textContent = "";
    const input = form && document.getElementById(nombre);
    if (input) input.removeAttribute("aria-invalid");
    $("#form-alert") && ($("#form-alert").textContent = "");
  }

  function mostrarErrores(errores) {
    let primero = null;
    for (const [campo, msg] of Object.entries(errores)) {
      const err = document.getElementById(`err-${campo}`);
      if (err) err.textContent = msg;
      const input = campo === "hora" ? ($("#slots input") || $("#fecha")) : document.getElementById(campo);
      if (input && campo !== "hora") input.setAttribute("aria-invalid", "true");
      if (!primero) primero = input;
    }
    if (primero) primero.focus();
  }

  function validar(datos) {
    const e = {};
    if (!datos.servicio) e.servicio = "Elige un servicio.";
    if (!datos.fecha) e.fecha = "Elige una fecha.";
    if (!datos.hora) e.hora = datos.fecha ? "Elige una hora." : "Primero elige una fecha.";
    if ((datos.nombre || "").trim().length < 2) e.nombre = "Escribe tu nombre completo.";
    if ((datos.telefono || "").replace(/\D/g, "").length < 7) e.telefono = "Escribe un teléfono válido.";
    if (datos.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(datos.email)) e.email = "Revisa el correo.";
    return e;
  }

  async function enviar(ev) {
    ev.preventDefault();
    const f = ev.currentTarget;
    const datos = Object.fromEntries(new FormData(f));
    const errores = validar(datos);
    if (Object.keys(errores).length) return mostrarErrores(errores);

    const btn = $("#btn-enviar");
    btn.disabled = true;
    btn.textContent = "Guardando…";
    try {
      const r = await fetch("/api/citas", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(datos),
      });
      const res = await r.json();
      if (!r.ok) {
        if (r.status === 409) await cargarHoras(datos.fecha);
        mostrarErrores(res.errores || {});
        if (!res.errores) $("#form-alert").textContent = "No pudimos guardar tu cita. Intenta de nuevo.";
        return;
      }
      confirmar(res.cita);
    } catch {
      $("#form-alert").textContent = "Sin conexión. Revisa tu internet e intenta de nuevo.";
    } finally {
      if (document.body.contains(btn)) { btn.disabled = false; btn.textContent = "Confirmar cita"; }
    }
  }

  function confirmar(cita) {
    const servicio = clinica.servicios.find((s) => s.id === cita.servicio)?.nombre || cita.servicio;
    card.innerHTML = `
      <div class="confirm">
        <div class="check"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg></div>
        <h3 tabindex="-1" id="confirm-title">Listo, tu cita está confirmada.</h3>
        <p class="muted" style="margin-top:8px">Ya está guardada en la base de datos. Ábrela en el panel de la clínica para verla junto a las demás.</p>
        <dl>
          <dt>Servicio</dt><dd data-k="servicio"></dd>
          <dt>Fecha</dt><dd data-k="fecha"></dd>
          <dt>Hora</dt><dd data-k="hora"></dd>
          <dt>A nombre de</dt><dd data-k="nombre"></dd>
          <dt>N.º de cita</dt><dd data-k="id" style="font-variant-numeric:tabular-nums"></dd>
        </dl>
        <div class="acciones">
          <a class="btn btn-primary" href="/admin">Verla en el panel</a>
          <button class="btn btn-secondary" type="button" id="otra">Agendar otra cita</button>
        </div>
      </div>`;
    const set = (k, v) => ($(`[data-k="${k}"]`, card).textContent = v);
    set("servicio", servicio);
    set("fecha", fechaLarga(cita.fecha));
    set("hora", cita.hora);
    set("nombre", cita.nombre);
    set("id", cita.id.slice(0, 8).toUpperCase());
    card.scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    $("#confirm-title").focus({ preventScroll: true });
    $("#otra").addEventListener("click", reiniciar);
    refrescarProxima();
  }

  async function refrescarProxima() {
    try {
      clinica.proxima = (await (await fetch("/api/clinica")).json()).proxima;
      pintarProxima();
    } catch {}
  }

  function reiniciar() {
    card.innerHTML = formHTML;
    prepararFormulario();
    $("#servicio").focus();
  }

  // ─── Nav ───────────────────────────────────────────────────
  const nav = $("#nav");
  addEventListener("scroll", () => nav.classList.toggle("scrolled", scrollY > 8), { passive: true });
  $("#anio").textContent = new Date().getFullYear();

  cargarClinica();
})();
