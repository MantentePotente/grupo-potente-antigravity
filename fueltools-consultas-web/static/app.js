/* Frontend del Portal Privado de Consultas Técnicas Fueltools */

const state = {
  user: null,
  usersCache: [],
  userFilter: "all",
  stats: null,
  activeResetToken: null,
  lastGeneratedResetUrl: "",
};

const $ = (id) => document.getElementById(id);

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function renderSimpleMarkdown(md) {
  const safe = escapeHtml(md || "");
  return safe
    .split(/\n\n+/)
    .map((block) => {
      let html = block
        .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        .replace(/\*(.+?)\*/g, "<em>$1</em>")
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\n/g, "<br>");
      return `<p>${html}</p>`;
    })
    .join("");
}

function showAlert(elId, msg, type = "error") {
  const el = $(elId);
  el.textContent = msg;
  el.className = `alert ${type}`;
  el.classList.remove("hidden");
}

function hideAlert(elId) {
  $(elId).classList.add("hidden");
}

async function api(url, opts = {}) {
  const res = await fetch(url, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  let data = {};
  try {
    data = await res.json();
  } catch (_) {}
  if (res.status === 401 && url !== "/api/auth/login" && url !== "/api/auth/me") {
    // Sesión revocada o expirada → expulsar a login inmediatamente
    state.user = null;
    renderAuthScreen(data.error || "Tu sesión expiró o tu acceso fue desactivado.");
    throw new Error(data.error || "No autorizado");
  }
  return { status: res.status, ok: res.ok, data };
}

/* ==================== AUTH ==================== */
function renderAuthScreen(notice = "") {
  $("app-view").classList.add("hidden");
  $("auth-view").classList.remove("hidden");
  if (notice) {
    showAlert("auth-alert", notice, "warn");
  } else {
    hideAlert("auth-alert");
  }
}

function renderAppScreen() {
  $("auth-view").classList.add("hidden");
  $("app-view").classList.remove("hidden");
  $("user-name-label").textContent = state.user.full_name;
  $("user-company-label").textContent = `${state.user.company}${state.user.role === "admin" ? " · Admin" : ""}`;

  if (state.user.role === "admin") {
    $("nav-admin").classList.remove("hidden");
    if (window.location.hash === "#admin") {
      switchSection("admin");
    }
  } else {
    $("nav-admin").classList.add("hidden");
    switchSection("search");
  }
  loadCatalogStats();
  loadMyEscalations();
  if (state.user.role === "admin") {
    loadPendingBadge();
  }
}

function switchAuthTab(tab) {
  hideAlert("auth-alert");
  $("login-form").classList.add("hidden");
  $("register-form").classList.add("hidden");
  $("forgot-form").classList.add("hidden");
  $("reset-form").classList.add("hidden");
  $("tab-login").classList.remove("active");
  $("tab-register").classList.remove("active");

  if (tab === "login") {
    $("tab-login").classList.add("active");
    $("login-form").classList.remove("hidden");
  } else if (tab === "register") {
    $("tab-register").classList.add("active");
    $("register-form").classList.remove("hidden");
  } else if (tab === "forgot") {
    $("tab-login").classList.add("active");
    $("forgot-form").classList.remove("hidden");
  } else if (tab === "reset") {
    $("tab-login").classList.add("active");
    $("reset-form").classList.remove("hidden");
  }
}

async function handleResetTokenFromUrl() {
  const params = new URLSearchParams(window.location.search);
  const token = (params.get("reset_token") || "").trim();
  if (!token) return false;

  state.activeResetToken = token;
  renderAuthScreen();
  switchAuthTab("reset");
  $("reset-user-banner").textContent = "Validando enlace de reinicio...";
  $("btn-reset-submit").disabled = true;

  const { ok, data } = await api(`/api/auth/reset-password/validate?token=${encodeURIComponent(token)}`);
  if (!ok || !data.ok) {
    $("reset-user-banner").innerHTML = `<strong>Enlace no válido:</strong> ${escapeHtml(data.message || "Expirado o ya utilizado.")}`;
    showAlert("auth-alert", data.message || "Enlace inválido o expirado.", "error");
    return true;
  }

  $("reset-user-banner").innerHTML = `Restableciendo contraseña para <strong>${escapeHtml(data.user.full_name)}</strong> (${escapeHtml(data.user.email)}).`;
  $("btn-reset-submit").disabled = false;
  return true;
}

function clearResetTokenFromUrl() {
  state.activeResetToken = null;
  if (window.location.search.includes("reset_token")) {
    window.history.replaceState({}, document.title, window.location.pathname);
  }
}

function switchSection(section) {
  if (section === "admin" && state.user?.role === "admin") {
    $("section-search").classList.add("hidden");
    $("section-admin").classList.remove("hidden");
    $("nav-search").classList.remove("active");
    $("nav-admin").classList.add("active");
    if (window.location.hash !== "#admin") {
      window.history.replaceState(null, "", "#admin");
    }
    loadAdminDashboard();
  } else {
    $("section-admin").classList.add("hidden");
    $("section-search").classList.remove("hidden");
    $("nav-admin").classList.remove("active");
    $("nav-search").classList.add("active");
    if (window.location.hash === "#admin") {
      window.history.replaceState(null, "", window.location.pathname);
    }
  }
}

async function checkSession() {
  const isResetFlow = await handleResetTokenFromUrl();
  if (isResetFlow) return;

  const { data } = await api("/api/auth/me");
  if (data.authenticated && data.user) {
    state.user = data.user;
    renderAppScreen();
  } else {
    renderAuthScreen();
  }
}

/* ==================== CATALOG & SEARCH ==================== */
async function loadCatalogStats() {
  try {
    const { ok, data } = await api("/api/catalog/stats");
    if (!ok) return;
    state.stats = data;
    const pills = [];
    const modeLabel =
      data.catalog_mode === "strict_official"
        ? "Solo Oficiales FT-NOR-TEC-001"
        : data.catalog_mode === "confirmed_only"
        ? "Solo Confirmados"
        : "Catálogo Completo";
    pills.push(`<span class="pill pill-primary">${data.applications} confirmadas · ${data.morphologies} morfologías (${modeLabel})</span>`);
    if (data.psk_synced) {
      pills.push(`<span class="pill pill-ok">Stock PSK (G-): Sincronizado</span>`);
    } else {
      pills.push(`<span class="pill pill-warn">Stock PSK: Pendiente sync</span>`);
    }
    if (data.gemini_configured) {
      pills.push(`<span class="pill pill-dark">Gemini AI Activo</span>`);
    } else {
      pills.push(`<span class="pill pill-neutral">Motor Local</span>`);
    }
    $("catalog-status-pills").innerHTML = pills.join("");
  } catch (_) {}
}

async function runTechnicalQuery(queryText, confirmedVehicle = false) {
  const q = (queryText || "").trim();
  if (!q) return;
  $("query-input").value = q;
  $("search-loading").classList.remove("hidden");
  $("search-results-area").classList.add("hidden");
  $("clarification-card").classList.add("hidden");
  $("btn-search").disabled = true;

  try {
    const { ok, data } = await api("/api/query", {
      method: "POST",
      body: JSON.stringify({ query: q, confirmed_vehicle: confirmedVehicle }),
    });
    if (!ok) {
      alert(data.error || "No se pudo completar la consulta.");
      return;
    }
    if (data.needs_clarification && data.clarification) {
      renderClarificationCard(data.clarification);
      return;
    }
    renderQueryResults(data);
  } catch (err) {
    console.error(err);
  } finally {
    $("search-loading").classList.add("hidden");
    $("btn-search").disabled = false;
  }
}

function renderClarificationCard(cl) {
  $("search-results-area").classList.add("hidden");
  $("clarification-card").classList.remove("hidden");
  $("clarify-message").textContent = cl.message || "Confirma Marca, Modelo, Año y Motor para evitar errores.";

  const det = cl.detected || {};
  $("cl-marca").value = det.marca || "";
  $("cl-modelo").value = det.modelo || "";
  $("cl-ano").value = det.ano || "";
  $("cl-motor").value = det.motor || "";

  const variants = cl.suggested_variants || [];
  if (variants.length > 0) {
    $("clarify-variants-wrap").classList.remove("hidden");
    $("clarify-variants-list").innerHTML = variants
      .map(
        (v, idx) =>
          `<button type="button" class="variant-btn" data-vidx="${idx}">${escapeHtml(v.label)}</button>`
      )
      .join("");
    document.querySelectorAll("#clarify-variants-list .variant-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const v = variants[parseInt(btn.dataset.vidx, 10)];
        if (!v) return;
        const fullQ = [v.marca, v.modelo, v.ano_sugerido || v.rango_anos, v.motor].filter(Boolean).join(" ");
        runTechnicalQuery(fullQ, true);
      });
    });
  } else {
    $("clarify-variants-wrap").classList.add("hidden");
  }

  // Enfocar el primer campo que falte
  if (!$("cl-marca").value) $("cl-marca").focus();
  else if (!$("cl-modelo").value) $("cl-modelo").focus();
  else if (!$("cl-ano").value) $("cl-ano").focus();
  else $("cl-motor").focus();
}

function renderAvailabilityPills(item, pskSynced) {
  if (!pskSynced) {
    return `<span class="pill pill-warn">Existencia PSK: Pendiente de sincronización</span>`;
  }
  const empresas = item.empresas_disponibles || [];
  if (empresas.length > 0) {
    const compPills = empresas
      .map((e) => `<span class="pill pill-ok">✓ Disponible en ${escapeHtml(e)}</span>`)
      .join("");
    return compPills;
  }
  return `<span class="pill pill-neutral">Sin existencia registrada en FT / YK / PR</span>`;
}

function renderQueryResults(payload) {
  $("search-results-area").classList.remove("hidden");

  // AI / Technical Answer
  $("ai-answer-body").innerHTML = renderSimpleMarkdown(payload.answer);
  const badge = $("ai-mode-badge");
  if (payload.used_ai) {
    badge.textContent = "Gemini AI · FT-NOR-TEC-001";
    badge.className = "pill pill-primary";
  } else {
    badge.textContent = "Motor Técnico Local";
    badge.className = "pill pill-neutral";
  }

  // Escalation banner (auto-notified to José Gregorio via Telegram)
  const escBanner = $("escalation-banner");
  const esc = payload.escalation;
  if (esc) {
    escBanner.classList.remove("hidden");
    escBanner.innerHTML = esc.telegram_sent
      ? `📩 <strong>Enviado a Dirección Técnica (#ESC-${esc.id}) vía Telegram:</strong> José Gregorio fue notificado para confirmar esta aplicación. Apenas la apruebe, aparecerá en tus consultas confirmadas y en el catálogo.`
      : `📋 <strong>Registrado para Dirección Técnica (#ESC-${esc.id}):</strong> Esta consulta quedó en cola para confirmación técnica de José Gregorio.`;
    loadMyEscalations();
  } else {
    escBanner.classList.add("hidden");
  }

  const search = payload.search || {};
  const pskSynced = !!search.psk_synced;

  // Morphologies
  const morphs = search.morphologies || [];
  if (morphs.length > 0) {
    $("morphologies-section").classList.remove("hidden");
    $("morphologies-list").innerHTML = morphs
      .map((m) => {
        const disp = (m.disponibilidad_codigos || [])
          .filter((d) => d.disponible)
          .map((d) => `<span class="pill pill-ok">${escapeHtml(d.codigo)}: ${escapeHtml(d.empresas.join(", "))}</span>`)
          .join(" ");
        return `
          <div class="morph-card">
            <div class="morph-top">
              <span class="morph-code">${escapeHtml(m.codigo_morfologico)}</span>
              <span class="pill pill-primary">${escapeHtml(m.tipo_inyeccion || "Morfología")}</span>
            </div>
            ${m.familia_inyector ? `<div class="morph-detail"><strong>Familia:</strong> ${escapeHtml(m.fabricante_base ? m.fabricante_base + " · " : "")}${escapeHtml(m.familia_inyector)}</div>` : ""}
            ${m.kits_disponibles ? `<div class="morph-detail"><strong>Kits:</strong> ${escapeHtml(m.kits_disponibles)}</div>` : ""}
            ${m.despiece_texto ? `<div class="morph-detail"><strong>Despiece:</strong> ${escapeHtml(m.despiece_texto)}</div>` : ""}
            ${m.cotas_mm ? `<div class="morph-detail"><strong>Cotas:</strong> ${escapeHtml(m.cotas_mm)}</div>` : ""}
            ${disp ? `<div class="badge-row mt-12">${disp}</div>` : ""}
          </div>
        `;
      })
      .join("");
  } else {
    $("morphologies-section").classList.add("hidden");
  }

  // Application Cards
  const results = search.results || [];
  $("results-count-label").textContent = `${results.length} coincidencia(s) encontrada(s)`;

  if (results.length === 0) {
    $("results-list").innerHTML = `
      <div class="panel-card">
        <strong>Sin coincidencias directas en el catálogo actual.</strong>
        <p class="muted sm">Intenta buscar solo por marca y modelo, o por número OEM / código Fueltools. Si el vehículo aún no está homologado, repórtalo a Dirección Técnica (José Gregorio).</p>
      </div>`;
    return;
  }

  $("results-list").innerHTML = results
    .map((r) => {
      const vehicleTitle = [r.marca, r.modelo].filter(Boolean).join(" ") || r.descripcion || r.sku_principal;
      const subParts = [
        r.rango_anos ? `Años: ${r.rango_anos}` : "",
        r.motor ? `Motor: ${r.motor}` : "",
        r.cilindros ? `${r.cilindros} Cil.` : "",
        r.valvulas_tec || "",
      ].filter(Boolean);

      const sourcePill = r.es_oficial
        ? `<span class="pill pill-primary">Oficial FT-NOR-TEC-001</span>`
        : `<span class="pill pill-neutral">Maestro 2026</span>`;

      const confPill =
        r.confirmado === "SI"
          ? `<span class="pill pill-ok">Confirmado</span>`
          : `<span class="pill pill-warn">Por validar</span>`;

      const imgHtml = r.imagen_url
        ? `<img src="${escapeHtml(r.imagen_url)}" alt="${escapeHtml(r.sku_principal)}" loading="lazy" />`
        : `<div class="image-placeholder-code">${escapeHtml(r.codigo_morfologico || r.sku_principal || "FT")}</div>
           <div class="image-placeholder-sub">Imagen 1200×1200<br>pendiente</div>`;

      const despieceBlocks = [];
      if (r.microfiltro_mf) despieceBlocks.push(`<div class="despiece-item"><b>Microfiltro (MF)</b>${escapeHtml(r.microfiltro_mf)}</div>`);
      if (r.sellos_s) despieceBlocks.push(`<div class="despiece-item"><b>Sellos / O-rings (S)</b>${escapeHtml(r.sellos_s)}</div>`);
      if (r.partes_plasticas_pp) despieceBlocks.push(`<div class="despiece-item"><b>Partes Plásticas (PP)</b>${escapeHtml(r.partes_plasticas_pp)}</div>`);
      if (r.partes_metalicas_mp_clp) despieceBlocks.push(`<div class="despiece-item"><b>Metálicas / Clips (MP/CLP)</b>${escapeHtml(r.partes_metalicas_mp_clp)}</div>`);

      // Links
      const links = [];
      if (r.web_url) {
        links.push(`<a class="btn btn-primary sm" href="${escapeHtml(r.web_url)}" target="_blank" rel="noopener">Ver en Web ↗</a>`);
      }
      if (r.ficha_tecnica_url) {
        links.push(`<a class="btn btn-secondary sm" href="${escapeHtml(r.ficha_tecnica_url)}" target="_blank" rel="noopener">Ficha Técnica ↗</a>`);
      }
      if (links.length === 0) {
        links.push(`<span class="muted xs">Enlace técnico/web preparado a futuro</span>`);
      }

      // Per-SKU availability badges (only when PSK synced & multiple codes exist)
      let perCodeHtml = "";
      if (pskSynced && (r.disponibilidad_codigos || []).length > 1) {
        const availCodes = r.disponibilidad_codigos.filter((d) => d.disponible);
        if (availCodes.length > 0) {
          perCodeHtml = `<div class="badge-row">${availCodes
            .map((d) => `<span class="pill pill-ok">${escapeHtml(d.codigo)} → ${escapeHtml(d.empresas.join(", "))}</span>`)
            .join("")}</div>`;
        }
      }

      return `
        <article class="result-card">
          <div class="image-slot">${imgHtml}</div>
          <div class="card-main">
            <div class="card-header">
              <div>
                <h4 class="vehicle-title">${escapeHtml(vehicleTitle)}</h4>
                ${subParts.length ? `<div class="vehicle-sub">${escapeHtml(subParts.join(" · "))}</div>` : ""}
              </div>
              <div class="badge-row">
                ${r.year_match ? `<span class="pill pill-primary">Año exacto</span>` : ""}
                ${sourcePill}
                ${confPill}
              </div>
            </div>

            <div class="codes-grid">
              <div class="code-kv">
                <span>SKU / Kit Fueltools</span>
                <strong>${escapeHtml(r.kit_aplicable || r.sku_principal || "Por definir")}</strong>
              </div>
              <div class="code-kv">
                <span>Código Morfológico</span>
                <strong>${escapeHtml(r.codigo_morfologico || "—")}</strong>
              </div>
              <div class="code-kv">
                <span>OEM / Ref. Inyector</span>
                <strong>${escapeHtml(r.oem_codes || "—")}</strong>
              </div>
              ${r.categoria ? `<div class="code-kv"><span>Categoría</span><strong>${escapeHtml(r.categoria)}</strong></div>` : ""}
            </div>

            ${despieceBlocks.length ? `<div class="despiece-grid">${despieceBlocks.join("")}</div>` : ""}

            ${r.observaciones ? `<div class="card-notes"><strong>Notas técnicas:</strong> ${escapeHtml(r.observaciones)}</div>` : ""}

            ${perCodeHtml}

            <div class="stock-strip">
              <div class="stock-group">${renderAvailabilityPills(r, pskSynced)}</div>
              <div class="links-group">${links.join("")}</div>
            </div>
          </div>
        </article>
      `;
    })
    .join("");
}

/* ==================== ADMIN ==================== */
async function loadPendingBadge() {
  try {
    const { ok, data } = await api("/api/admin/users");
    if (!ok) return;
    const pending = (data.users || []).filter((u) => u.status === "pending").length;
    const badge = $("pending-badge");
    if (pending > 0) {
      badge.textContent = pending;
      badge.classList.remove("hidden");
    } else {
      badge.classList.add("hidden");
    }
  } catch (_) {}
}

async function loadMyEscalations() {
  try {
    const { ok, data } = await api("/api/escalations/mine");
    if (!ok) return;
    const list = data.escalations || [];
    const wrap = $("my-escalations-wrap");
    if (!list.length) {
      wrap.classList.add("hidden");
      return;
    }
    wrap.classList.remove("hidden");
    $("my-escalations-list").innerHTML = list
      .map((e) => {
        const pill =
          e.status === "approved"
            ? `<span class="pill pill-ok">✓ Confirmado por Dirección Técnica</span>`
            : e.status === "research_todo"
            ? `<span class="pill pill-primary">📌 En investigación técnica (JG)</span>`
            : `<span class="pill pill-warn">⏳ Esperando confirmación</span>`;
        return `
          <div class="active-reset-item" style="align-items:flex-start;">
            <div style="flex:1;">
              <div><strong>#ESC-${e.id}</strong> · «${escapeHtml(e.query_text)}» ${pill}</div>
              ${e.final_answer ? `<div class="mt-12" style="color:var(--ink)"><strong>Respuesta confirmada:</strong> ${escapeHtml(e.final_answer)}</div>` : `<div class="muted xs">Notificado a José Gregorio para validación técnica.</div>`}
            </div>
          </div>`;
      })
      .join("");
  } catch (_) {}
}

async function loadAdminDashboard() {
  hideAlert("admin-alert");
  await loadCatalogStats();
  const [usersRes, logsRes, assetsRes, settingsRes, resetsRes, escRes] = await Promise.all([
    api("/api/admin/users"),
    api("/api/admin/logs"),
    api("/api/admin/assets"),
    api("/api/admin/settings"),
    api("/api/admin/reset-tokens"),
    api("/api/admin/escalations"),
  ]);

  if (usersRes.ok) {
    state.usersCache = usersRes.data.users || [];
    renderUsersTable();
  }

  const pending = state.usersCache.filter((u) => u.status === "pending").length;
  const approved = state.usersCache.filter((u) => u.status === "approved").length;
  const st = state.stats || {};

  $("admin-kpis").innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">Pendientes por aprobar</div>
      <div class="kpi-value ${pending > 0 ? "warn" : ""}">${pending}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Usuarios aprobados</div>
      <div class="kpi-value accent">${approved}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Aplicaciones catálogo</div>
      <div class="kpi-value">${st.applications || 0}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Morfologías base</div>
      <div class="kpi-value">${st.morphologies || 0}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">PSK Gestión (G-)</div>
      <div class="kpi-value ${st.psk_synced ? "accent" : "warn"}">${st.psk_synced ? "Activo" : "Pendiente"}</div>
    </div>
  `;

  // Sync metadata
  if (st.last_sheets_sync) {
    $("sync-sheets-meta").textContent = `Última sync: ${st.last_sheets_sync.created_at} · Estado: ${st.last_sheets_sync.status.toUpperCase()} (${st.last_sheets_sync.records_count} registros)`;
  }
  if (st.last_psk_sync) {
    $("sync-psk-meta").textContent = `Última sync: ${st.last_psk_sync.created_at} · Estado: ${st.last_psk_sync.status.toUpperCase()}${st.last_psk_sync.status === "error" ? " — " + st.last_psk_sync.details.slice(0, 90) : ""}`;
  }

  // Gemini + SMTP status
  if (settingsRes.ok) {
    const g = settingsRes.data;
    $("gemini-status-box").innerHTML = g.gemini_configured
      ? `Estado: <strong style="color:var(--ok)">Activa</strong> (${escapeHtml(g.gemini_key_preview)})${g.gemini_from_env ? " · cargada desde .env.local" : ""}`
      : `Estado: <strong style="color:var(--warn)">No configurada</strong> — el portal usa el motor técnico local hasta que pegues tu API Key.`;

    $("smtp-status-box").innerHTML = g.smtp_configured
      ? `Correo automático: <strong style="color:var(--ok)">Activo</strong> (${escapeHtml(g.smtp_user)} vía ${escapeHtml(g.smtp_host)}:${g.smtp_port})`
      : `Correo automático: <strong style="color:var(--warn)">Sin configurar</strong> — los enlaces de reinicio se generan aquí para copiar y enviar (WhatsApp/email).`;
    if (g.smtp_host) $("smtp-host").value = g.smtp_host;
    if (g.smtp_port) $("smtp-port").value = g.smtp_port;
    if (g.smtp_user) $("smtp-user").value = g.smtp_user;

    $("telegram-status-box").innerHTML = g.telegram_ready
      ? `Estado: <strong style="color:var(--ok)">Activo y vinculado</strong> (Chat ID: <code>${escapeHtml(g.telegram_chat_id)}</code>)`
      : g.telegram_token_configured
      ? `Estado: <strong style="color:var(--warn)">Token guardado — falta vincular tu chat</strong>: abre tu bot en Telegram y envíale <code>/start</code>.`
      : `Estado: <strong style="color:var(--warn)">Sin configurar</strong> — crea un bot con <code>@BotFather</code> en Telegram y pega aquí el token.`;
    if (g.telegram_chat_id) $("tg-chat-id").value = g.telegram_chat_id;
    if (g.catalog_mode) {
      $("catalog-mode-select").value = g.catalog_mode;
      const stInfo = state.stats || {};
      $("catalog-mode-summary").textContent =
        `Activas al equipo: ${stInfo.applications || 0} aplicaciones (Oficiales FT-NOR-TEC-001: ${stInfo.applications_official || 0} · Confirmadas totales: ${stInfo.applications_confirmed || 0} · Base total con Por validar: ${stInfo.applications_total || 0}).`;
    }
  }

  // Admin Escalations table
  if (escRes && escRes.ok) {
    const escs = escRes.data.escalations || [];
    $("admin-escalations-tbody").innerHTML = escs.length
      ? escs
          .map((e) => {
            let stPill = `<span class="pill pill-warn">Pendiente respuesta</span>`;
            if (e.status === "research_todo") stPill = `<span class="pill pill-primary">📌 Pendiente por investigar</span>`;
            if (e.status === "draft_ready") stPill = `<span class="pill pill-primary">Borrador listo (por aprobar)</span>`;
            if (e.status === "approved") stPill = `<span class="pill pill-ok">Aprobado y en catálogo</span>`;
            if (e.status === "discarded") stPill = `<span class="pill pill-neutral">Descartado</span>`;

            const answerPreview = e.final_answer || e.structured?.respuesta_equipo || e.admin_reply_raw || "Esperando tu respuesta por Telegram (texto, voz o foto)...";
            const extraCodes = [e.structured?.codigo_morfologico, e.structured?.kit_aplicable].filter(Boolean).join(" · ");

            const btns = [];
            if (e.status === "draft_ready") {
              btns.push(`<button class="btn btn-ok sm" onclick="approveEscalationWeb(${e.id})">Aprobar y guardar</button>`);
            }
            if (e.status === "open" || e.status === "research_todo" || e.status === "draft_ready") {
              btns.push(`<button class="btn btn-danger sm" onclick="discardEscalationWeb(${e.id})">Descartar</button>`);
            }

            return `
              <tr>
                <td><strong>#ESC-${e.id}</strong><div class="muted xs">${escapeHtml((e.created_at || "").slice(0, 16).replace("T", " "))}</div></td>
                <td>
                  <strong>${escapeHtml(e.query_text)}</strong>
                  <div class="muted xs">${escapeHtml(e.user_name)} (${escapeHtml(e.user_company)})</div>
                </td>
                <td>${stPill}</td>
                <td class="xs">
                  ${extraCodes ? `<div><code>${escapeHtml(extraCodes)}</code></div>` : ""}
                  ${escapeHtml(answerPreview.slice(0, 200))}
                </td>
                <td><div class="actions-cell">${btns.join("") || "—"}</div></td>
              </tr>`;
          })
          .join("")
      : `<tr><td colspan="5" class="muted">No hay consultas escaladas aún.</td></tr>`;
  }

  // Active reset tokens
  if (resetsRes && resetsRes.ok) {
    const tokens = resetsRes.data.tokens || [];
    if (tokens.length > 0) {
      $("active-resets-wrap").classList.remove("hidden");
      $("active-resets-list").innerHTML = tokens
        .map(
          (t) => `
          <div class="active-reset-item">
            <div>
              <strong>${escapeHtml(t.full_name)}</strong> (${escapeHtml(t.email)})
              <span class="pill ${t.email_sent ? "pill-ok" : "pill-warn"}">${t.email_sent ? "Enviado por email" : "Pendiente entregar"}</span>
              <div class="muted xs">Expira: ${escapeHtml(t.expires_at)}</div>
            </div>
            <button class="btn btn-secondary sm" type="button" onclick="copyTextValue('${escapeHtml(t.reset_url)}')">Copiar enlace</button>
          </div>`
        )
        .join("");
    } else {
      $("active-resets-wrap").classList.add("hidden");
    }
  }

  // Assets table
  if (assetsRes.ok) {
    const assets = assetsRes.data.assets || [];
    $("admin-assets-tbody").innerHTML = assets.length
      ? assets
          .slice(0, 25)
          .map(
            (a) => `
          <tr>
            <td><strong>${escapeHtml(a.codigo)}</strong></td>
            <td>${a.web_url ? `<a href="${escapeHtml(a.web_url)}" target="_blank" rel="noopener">Abrir web ↗</a>` : "—"}</td>
            <td>${a.ficha_tecnica_url ? `<a href="${escapeHtml(a.ficha_tecnica_url)}" target="_blank" rel="noopener">Ver ficha ↗</a>` : "—"}</td>
            <td>${a.imagen_url ? `<code>${escapeHtml(a.imagen_url)}</code>` : "—"}</td>
          </tr>`
          )
          .join("")
      : `<tr><td colspan="4" class="muted">Aún no hay activos registrados.</td></tr>`;
  }

  // Query logs
  if (logsRes.ok) {
    const queries = logsRes.data.queries || [];
    $("admin-queries-tbody").innerHTML = queries.length
      ? queries
          .map(
            (q) => `
          <tr>
            <td class="xs">${escapeHtml(q.created_at)}</td>
            <td>${escapeHtml(q.user_email)}</td>
            <td>${escapeHtml(q.query_text)}</td>
            <td>${q.results_count}</td>
            <td><span class="pill ${q.used_ai ? "pill-primary" : "pill-neutral"}">${q.used_ai ? "Gemini AI" : "Local"}</span></td>
          </tr>`
          )
          .join("")
      : `<tr><td colspan="5" class="muted">Aún no hay consultas registradas.</td></tr>`;
  }

  loadPendingBadge();
}

function renderUsersTable() {
  const filtered = state.usersCache.filter((u) => state.userFilter === "all" || u.status === state.userFilter);
  if (!filtered.length) {
    $("admin-users-tbody").innerHTML = `<tr><td colspan="5" class="muted">No hay usuarios en esta vista.</td></tr>`;
    return;
  }
  $("admin-users-tbody").innerHTML = filtered
    .map((u) => {
      let statusPill = `<span class="pill pill-warn">Pendiente</span>`;
      if (u.status === "approved") statusPill = `<span class="pill pill-ok">Aprobado</span>`;
      if (u.status === "disabled") statusPill = `<span class="pill pill-danger">Desactivado</span>`;

      let actions = `<div class="actions-cell"><span class="muted xs">Admin</span><button class="btn btn-secondary sm" onclick="sendUserResetLink(${u.id})">Enlace clave</button></div>`;
      if (u.role !== "admin") {
        const btns = [];
        if (u.status !== "approved") {
          btns.push(`<button class="btn btn-ok sm" onclick="changeUserStatus(${u.id}, 'approved')">${u.status === "disabled" ? "Reactivar" : "Aprobar"}</button>`);
        }
        if (u.status !== "disabled") {
          btns.push(`<button class="btn btn-danger sm" onclick="changeUserStatus(${u.id}, 'disabled')">Desactivar</button>`);
        }
        btns.push(`<button class="btn btn-secondary sm" onclick="sendUserResetLink(${u.id})">Enlace clave</button>`);
        actions = `<div class="actions-cell">${btns.join("")}</div>`;
      }

      return `
        <tr>
          <td>
            <strong>${escapeHtml(u.full_name)}</strong>
            <div class="muted xs">${escapeHtml(u.email)}</div>
          </td>
          <td>${escapeHtml(u.company)}</td>
          <td>${statusPill}</td>
          <td class="xs">
            Reg: ${escapeHtml((u.created_at || "").slice(0, 10))}
            ${u.last_login_at ? `<br>Ingreso: ${escapeHtml(u.last_login_at.slice(0, 16).replace("T", " "))}` : ""}
          </td>
          <td>${actions}</td>
        </tr>`;
    })
    .join("");
}

window.changeUserStatus = async function (userId, newStatus) {
  const { ok, data } = await api(`/api/admin/users/${userId}/status`, {
    method: "POST",
    body: JSON.stringify({ status: newStatus }),
  });
  showAlert("admin-alert", data.message || data.error || "Listo", ok ? "success" : "error");
  loadAdminDashboard();
};

window.copyTextValue = async function (text) {
  try {
    await navigator.clipboard.writeText(text);
    showAlert("admin-alert", "Enlace copiado al portapapeles. Ya puedes pegarlo y enviarlo.", "success");
  } catch (_) {
    window.prompt("Copia este enlace de reinicio:", text);
  }
};

window.sendUserResetLink = async function (userId) {
  const { ok, data } = await api(`/api/admin/users/${userId}/reset-link`, {
    method: "POST",
    body: JSON.stringify({}),
  });
  if (!ok) {
    showAlert("admin-alert", data.error || "No se pudo generar el enlace.", "error");
    return;
  }
  state.lastGeneratedResetUrl = data.reset_url;
  $("reset-link-title").textContent = `Enlace para ${data.full_name} (${data.email}) · válido ${data.expires_minutes} min:`;
  $("reset-link-url").textContent = data.reset_url;
  $("reset-link-box").classList.remove("hidden");
  showAlert("admin-alert", data.message, "success");
  loadAdminDashboard();
};

window.approveEscalationWeb = async function (escId) {
  const { ok, data } = await api(`/api/admin/escalations/${escId}/approve`, {
    method: "POST",
    body: JSON.stringify({}),
  });
  showAlert("admin-alert", data.message || data.error, ok ? "success" : "error");
  loadAdminDashboard();
};

window.discardEscalationWeb = async function (escId) {
  const { ok, data } = await api(`/api/admin/escalations/${escId}/discard`, {
    method: "POST",
    body: JSON.stringify({}),
  });
  showAlert("admin-alert", data.message || data.error, ok ? "success" : "error");
  loadAdminDashboard();
};

/* ==================== EVENT LISTENERS ==================== */
document.addEventListener("DOMContentLoaded", () => {
  $("tab-login").addEventListener("click", () => {
    clearResetTokenFromUrl();
    switchAuthTab("login");
  });
  $("tab-register").addEventListener("click", () => {
    clearResetTokenFromUrl();
    switchAuthTab("register");
  });
  $("btn-show-forgot").addEventListener("click", () => {
    $("forgot-email").value = $("login-email").value || "";
    switchAuthTab("forgot");
  });
  $("btn-back-login-1").addEventListener("click", () => switchAuthTab("login"));
  $("btn-back-login-2").addEventListener("click", () => {
    clearResetTokenFromUrl();
    switchAuthTab("login");
  });

  $("forgot-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAlert("auth-alert");
    const btn = $("btn-forgot-submit");
    btn.disabled = true;
    btn.textContent = "Enviando...";
    try {
      const { ok, data } = await api("/api/auth/forgot-password", {
        method: "POST",
        body: JSON.stringify({ email: $("forgot-email").value }),
      });
      showAlert("auth-alert", data.message || "Solicitud procesada.", ok ? "success" : "error");
      if (ok) $("forgot-form").reset();
    } finally {
      btn.disabled = false;
      btn.textContent = "Enviar enlace de reinicio";
    }
  });

  $("reset-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAlert("auth-alert");
    const p1 = $("reset-new-pw").value;
    const p2 = $("reset-confirm-pw").value;
    if (p1 !== p2) {
      showAlert("auth-alert", "Las contraseñas no coinciden.", "error");
      return;
    }
    const { ok, data } = await api("/api/auth/reset-password", {
      method: "POST",
      body: JSON.stringify({
        token: state.activeResetToken,
        new_password: p1,
      }),
    });
    if (!ok) {
      showAlert("auth-alert", data.message || "No se pudo actualizar la contraseña.", "error");
      return;
    }
    $("reset-form").reset();
    clearResetTokenFromUrl();
    switchAuthTab("login");
    showAlert("auth-alert", data.message, "success");
  });

  $("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAlert("auth-alert");
    const { ok, data } = await api("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({
        email: $("login-email").value,
        password: $("login-password").value,
      }),
    });
    if (!ok) {
      const type = data.user?.status === "pending" ? "warn" : "error";
      showAlert("auth-alert", data.message || "Error al iniciar sesión.", type);
      return;
    }
    state.user = data.user;
    $("login-password").value = "";
    renderAppScreen();
  });

  $("register-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAlert("auth-alert");
    const { ok, data } = await api("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({
        full_name: $("reg-name").value,
        email: $("reg-email").value,
        company: $("reg-company").value,
        password: $("reg-password").value,
      }),
    });
    showAlert("auth-alert", data.message || "Error al registrar.", ok ? "success" : "error");
    if (ok) {
      $("register-form").reset();
      switchAuthTab("login");
      showAlert("auth-alert", data.message, "success");
    }
  });

  $("btn-logout").addEventListener("click", async () => {
    await api("/api/auth/logout", { method: "POST" });
    state.user = null;
    renderAuthScreen();
  });

  $("nav-search").addEventListener("click", () => switchSection("search"));
  $("nav-admin").addEventListener("click", () => switchSection("admin"));
  $("btn-refresh-admin").addEventListener("click", loadAdminDashboard);

  $("search-form").addEventListener("submit", (e) => {
    e.preventDefault();
    runTechnicalQuery($("query-input").value);
  });

  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => runTechnicalQuery(chip.dataset.q));
  });

  document.querySelectorAll("#user-filters .filter-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#user-filters .filter-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.userFilter = btn.dataset.filter;
      renderUsersTable();
    });
  });

  $("btn-sync-sheets").addEventListener("click", async () => {
    const btn = $("btn-sync-sheets");
    btn.disabled = true;
    btn.textContent = "Sincronizando...";
    try {
      const { ok, data } = await api("/api/admin/sync/sheets", { method: "POST" });
      if (ok) {
        showAlert(
          "admin-alert",
          `Google Sheets sincronizado: ${data.applications} aplicaciones y ${data.morphologies} morfologías actualizadas.`,
          "success"
        );
      } else {
        showAlert("admin-alert", `Error sincronizando Sheets: ${data.error}`, "error");
      }
      loadAdminDashboard();
    } finally {
      btn.disabled = false;
      btn.textContent = "Sincronizar Sheets";
    }
  });

  $("btn-sync-psk").addEventListener("click", async () => {
    const btn = $("btn-sync-psk");
    btn.disabled = true;
    btn.textContent = "Consultando PSK...";
    try {
      const { ok, data } = await api("/api/admin/sync/psk", { method: "POST" });
      if (ok) {
        showAlert(
          "admin-alert",
          `PSK (Gestión G-) sincronizado: ${data.available_skus} SKUs con disponibilidad activa en Fueltools / YAKO / Puente Real.`,
          "success"
        );
      } else {
        showAlert("admin-alert", data.error || "No se pudo sincronizar PSK.", "warn");
      }
      loadAdminDashboard();
    } finally {
      btn.disabled = false;
      btn.textContent = "Sincronizar PSK";
    }
  });

  $("gemini-key-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const { ok, data } = await api("/api/admin/settings/gemini", {
      method: "POST",
      body: JSON.stringify({ api_key: $("gemini-key-input").value }),
    });
    showAlert("admin-alert", data.message || data.error, ok ? "success" : "error");
    if (ok) $("gemini-key-input").value = "";
    loadAdminDashboard();
  });

  $("asset-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const { ok, data } = await api("/api/admin/assets", {
      method: "POST",
      body: JSON.stringify({
        codigo: $("asset-codigo").value,
        web_url: $("asset-web").value,
        ficha_tecnica_url: $("asset-ficha").value,
        imagen_url: $("asset-img").value,
      }),
    });
    showAlert("admin-alert", data.message || data.error, ok ? "success" : "error");
    if (ok) $("asset-form").reset();
    loadAdminDashboard();
  });

  $("btn-copy-reset-link").addEventListener("click", () => {
    if (state.lastGeneratedResetUrl) {
      window.copyTextValue(state.lastGeneratedResetUrl);
    }
  });

  $("smtp-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const { ok, data } = await api("/api/admin/settings/smtp", {
      method: "POST",
      body: JSON.stringify({
        host: $("smtp-host").value,
        port: parseInt($("smtp-port").value || "587", 10),
        user: $("smtp-user").value,
        password: $("smtp-password").value,
        sender: $("smtp-user").value,
      }),
    });
    showAlert("admin-alert", data.message || data.error, ok ? "success" : "error");
    if (ok) $("smtp-password").value = "";
    loadAdminDashboard();
  });

  $("btn-test-smtp").addEventListener("click", async () => {
    const btn = $("btn-test-smtp");
    btn.disabled = true;
    btn.textContent = "Enviando prueba...";
    try {
      const { ok, data } = await api("/api/admin/settings/smtp/test", {
        method: "POST",
        body: JSON.stringify({}),
      });
      showAlert("admin-alert", data.message || data.error, ok ? "success" : "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Enviar correo de prueba";
    }
  });

  $("btn-manual-escalate").addEventListener("click", async () => {
    const q = ($("query-input").value || "").trim();
    if (!q) return;
    const btn = $("btn-manual-escalate");
    btn.disabled = true;
    btn.textContent = "Enviando...";
    try {
      const { ok, data } = await api("/api/escalations", {
        method: "POST",
        body: JSON.stringify({ query: q }),
      });
      const escBanner = $("escalation-banner");
      escBanner.classList.remove("hidden");
      escBanner.innerHTML = ok
        ? `📩 <strong>${escapeHtml(data.message)}</strong>`
        : `⚠️ ${escapeHtml(data.error || "No se pudo escalar.")}`;
      if (ok) loadMyEscalations();
    } finally {
      btn.disabled = false;
      btn.textContent = "Pedir confirmación técnica";
    }
  });

  $("btn-refresh-my-esc").addEventListener("click", loadMyEscalations);

  $("telegram-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const { ok, data } = await api("/api/admin/settings/telegram", {
      method: "POST",
      body: JSON.stringify({
        bot_token: $("tg-bot-token").value,
        chat_id: $("tg-chat-id").value,
      }),
    });
    showAlert("admin-alert", data.message || data.error, ok ? "success" : "error");
    if (ok) $("tg-bot-token").value = "";
    loadAdminDashboard();
  });

  $("btn-test-tg").addEventListener("click", async () => {
    const btn = $("btn-test-tg");
    btn.disabled = true;
    btn.textContent = "Enviando prueba...";
    try {
      const { ok, data } = await api("/api/admin/settings/telegram/test", {
        method: "POST",
        body: JSON.stringify({}),
      });
      showAlert("admin-alert", data.message || data.error, ok ? "success" : "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Enviar mensaje de prueba";
    }
  });

  $("clarify-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const fullQ = [
      $("cl-marca").value.trim(),
      $("cl-modelo").value.trim(),
      $("cl-ano").value.trim(),
      $("cl-motor").value.trim(),
    ]
      .filter(Boolean)
      .join(" ");
    if (fullQ) runTechnicalQuery(fullQ, true);
  });

  $("catalog-mode-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const { ok, data } = await api("/api/admin/settings/catalog-mode", {
      method: "POST",
      body: JSON.stringify({ mode: $("catalog-mode-select").value }),
    });
    showAlert("admin-alert", data.message || data.error, ok ? "success" : "error");
    loadAdminDashboard();
  });

  $("admin-pw-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const { ok, data } = await api("/api/admin/password", {
      method: "POST",
      body: JSON.stringify({
        current_password: $("pw-current").value,
        new_password: $("pw-new").value,
      }),
    });
    showAlert("admin-alert", data.message || data.error, ok ? "success" : "error");
    if (ok) $("admin-pw-form").reset();
  });

  checkSession();
});
