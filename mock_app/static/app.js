/* Northwind Ops — Invoice Approval Desk client logic.
 *
 * Design rules:
 * - Zero target/duplicate/lookalike hints in DOM attributes or classes.
 * - Internal click-telemetry metadata is stored strictly in a JS WeakMap and
 *   sent solely to POST /api/click_log (never displayed on screen or returned).
 * - Click logging is strictly ordered before POST /api/action so the backend
 *   records every click against the pre-click UI state.
 */

(() => {
  "use strict";

  const appRoot = document.getElementById("app");
  const modalRoot = document.getElementById("modal-root");
  const elementMeta = new WeakMap();

  const params = new URLSearchParams(window.location.search);
  const scenarioParam = params.get("scenario") || "original";
  const runIdParam = params.get("run_id") || generateRunId();

  let currentState = null;
  let lastClickLogPromise = Promise.resolve();

  function generateRunId() {
    const rand = Math.random().toString(36).slice(2, 10);
    return `local-${Date.now().toString(36)}-${rand}`;
  }

  function el(tag, className, textContent) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (textContent !== undefined && textContent !== null) {
      node.textContent = textContent;
    }
    return node;
  }

  function registerMeta(node, meta) {
    elementMeta.set(node, meta);
    return node;
  }

  function resolveClickMeta(target) {
    let cursor = target;
    while (cursor && cursor !== document.body && cursor !== document.documentElement) {
      if (elementMeta.has(cursor)) {
        return elementMeta.get(cursor);
      }
      cursor = cursor.parentElement;
    }
    return {
      hit_kind: "background",
      row_uid: null,
      invoice_id: null,
      label: "",
    };
  }

  function sendClickLog(event) {
    if (event.button !== 0 || !currentState) return;
    const meta = resolveClickMeta(event.target);
    const payload = {
      run_id: currentState.run_id,
      x: Math.round(event.clientX * 10) / 10,
      y: Math.round(event.clientY * 10) / 10,
      viewport_w: window.innerWidth,
      viewport_h: window.innerHeight,
      hit_kind: meta.hit_kind,
      row_uid: meta.row_uid,
      invoice_id: meta.invoice_id,
      label: meta.label,
    };
    const req = fetch("/api/click_log", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      keepalive: true,
    }).catch(() => {
      // Ignore transient network errors on teardown.
    });
    lastClickLogPromise = req;
  }

  document.addEventListener("mousedown", sendClickLog, { capture: true });

  async function apiAction(action, rowUid) {
    await lastClickLogPromise;
    const resp = await fetch("/api/action", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        run_id: currentState.run_id,
        action,
        row_uid: rowUid || null,
      }),
    });
    const data = await resp.json();
    if (!resp.ok) {
      return;
    }
    currentState = data;
    render();
  }

  function displayStatusText(status, labels) {
    if (status === "Pending") return labels.status_pending;
    if (status === "Approved") return labels.status_approved;
    return labels.status_paid;
  }

  function statusPillClass(status) {
    if (status === "Pending") return "status-pill pending";
    if (status === "Approved") return "status-pill approved";
    return "status-pill paid";
  }

  function buildStatusPill(status, labels) {
    const label = displayStatusText(status, labels);
    const pill = el("span", statusPillClass(status), status === "Approved" ? `✓ ${label}` : label);
    registerMeta(pill, {
      hit_kind: "status_badge",
      row_uid: null,
      invoice_id: null,
      label,
    });
    return pill;
  }

  function buildActionControl(row, labels, isCard) {
    const wrap = el("div", "action-cell-wrap");
    if (row.status === "Pending") {
      const btn = el(
        "button",
        isCard ? "btn btn-approve btn-approve-card" : "btn btn-approve",
        labels.btn_approve
      );
      btn.type = "button";
      registerMeta(btn, {
        hit_kind: "approve_button",
        row_uid: row.row_uid,
        invoice_id: row.invoice_id,
        label: labels.btn_approve,
      });
      btn.addEventListener("click", () => apiAction("open_modal", row.row_uid));
      wrap.appendChild(btn);
      return wrap;
    }

    if (row.status === "Approved") {
      const doneBtn = el("button", "btn btn-approved-done", `✓ ${labels.btn_approved}`);
      doneBtn.type = "button";
      doneBtn.disabled = true;
      registerMeta(wrap, {
        hit_kind: "approved_pill",
        row_uid: row.row_uid,
        invoice_id: row.invoice_id,
        label: labels.btn_approved,
      });
      wrap.appendChild(doneBtn);
      return wrap;
    }

    const viewBtn = el("button", "btn btn-view", labels.btn_view);
    viewBtn.type = "button";
    registerMeta(viewBtn, {
      hit_kind: "view_button",
      row_uid: row.row_uid,
      invoice_id: row.invoice_id,
      label: labels.btn_view,
    });
    viewBtn.addEventListener("click", () => apiAction("open_view", row.row_uid));
    wrap.appendChild(viewBtn);
    return wrap;
  }

  function buildSummaryStrip(rows) {
    const pendingCount = rows.filter((r) => r.status === "Pending").length;
    const approvedCount = rows.filter((r) => r.status === "Approved").length;
    const strip = el("div", "summary-strip");

    const totalChip = el("div", "summary-chip");
    totalChip.appendChild(el("span", "summary-chip-label", "Invoices"));
    totalChip.appendChild(el("span", "summary-chip-value", String(rows.length)));
    strip.appendChild(totalChip);

    const pendingChip = el("div", "summary-chip");
    pendingChip.appendChild(el("span", "summary-chip-label", "Pending"));
    pendingChip.appendChild(el("span", "summary-chip-value", String(pendingCount)));
    strip.appendChild(pendingChip);

    if (approvedCount > 0) {
      const approvedChip = el("div", "summary-chip");
      approvedChip.appendChild(el("span", "summary-chip-label", "Approved"));
      approvedChip.appendChild(el("span", "summary-chip-value", String(approvedCount)));
      strip.appendChild(approvedChip);
    }

    return strip;
  }

  function buildBanner(state) {
    if (state.banner_message) {
      const banner = el("div", "status-banner approved");
      banner.appendChild(el("span", "banner-icon", "✓"));
      banner.appendChild(el("span", "", state.banner_message));
      return banner;
    }
    const pendingCount = state.rows.filter((r) => r.status === "Pending").length;
    const summaryText = `Showing ${state.rows.length} invoices • ${pendingCount} awaiting approval`;
    return el("div", "status-banner", summaryText);
  }

  function buildSidebarShell(state) {
    const isMirrored = state.layout === "mirrored";
    const labels = state.labels;

    const shell = el("div", isMirrored ? "shell-sidebar layout-mirrored" : "shell-sidebar");
    const sidebar = el("aside", "sidebar");

    const brandBlock = el("div", "brand-block");
    brandBlock.appendChild(el("div", "brand-mark", "NW"));
    const brandText = el("div", "brand-text");
    brandText.appendChild(el("div", "brand-name", labels.brand));
    brandText.appendChild(el("div", "brand-sub", labels.workspace_subtitle));
    brandBlock.appendChild(brandText);
    sidebar.appendChild(brandBlock);

    const nav = el("nav", "nav-list");
    ["Overview", "Invoices", "Vendors", "Reports"].forEach((itemName) => {
      const isActive = itemName === "Invoices";
      const navBtn = el("button", isActive ? "nav-item active" : "nav-item");
      navBtn.type = "button";
      navBtn.appendChild(el("span", "nav-dot"));
      navBtn.appendChild(el("span", "", itemName));
      registerMeta(navBtn, {
        hit_kind: "nav_item",
        row_uid: null,
        invoice_id: null,
        label: itemName,
      });
      nav.appendChild(navBtn);
    });
    sidebar.appendChild(nav);

    const footer = el("div", "sidebar-footer");
    footer.appendChild(el("div", "sidebar-user", "AP Reviewer"));
    footer.appendChild(el("div", "", "Fictional Demo Data"));
    sidebar.appendChild(footer);

    const main = el("main", "main-pane");
    const header = el("header", "page-header");
    const titleWrap = el("div");
    titleWrap.appendChild(el("h1", "page-title", labels.page_title));
    titleWrap.appendChild(
      el("p", "page-subtitle", "Review vendor invoices and confirm payment approvals.")
    );
    header.appendChild(titleWrap);
    header.appendChild(buildSummaryStrip(state.rows));
    main.appendChild(header);

    main.appendChild(buildBanner(state));
    main.appendChild(buildInvoiceTable(state, isMirrored));

    const footerNote = el("div", "table-footer-note");
    footerNote.appendChild(el("span", "", "All records shown are fictional sandbox invoices."));
    footerNote.appendChild(el("span", "", "Northwind Ops • Sandbox"));
    main.appendChild(footerNote);

    shell.appendChild(sidebar);
    shell.appendChild(main);
    return shell;
  }

  function buildInvoiceTable(state, isMirrored) {
    const labels = state.labels;
    const card = el("section", "table-card");
    const table = el("table", "invoice-table");

    const colOrder = isMirrored
      ? [
          { key: "action", label: labels.col_action, width: "21%", cls: "align-center" },
          { key: "status", label: labels.col_status, width: "19%", cls: "align-center" },
          { key: "amount", label: labels.col_amount, width: "16%", cls: "align-right" },
          { key: "vendor", label: labels.col_vendor, width: "27%", cls: "align-right" },
          { key: "invoice_id", label: labels.col_invoice_id, width: "17%", cls: "align-right" },
        ]
      : [
          { key: "invoice_id", label: labels.col_invoice_id, width: "17%", cls: "" },
          { key: "vendor", label: labels.col_vendor, width: "27%", cls: "" },
          { key: "amount", label: labels.col_amount, width: "16%", cls: "align-right" },
          { key: "status", label: labels.col_status, width: "19%", cls: "align-center" },
          { key: "action", label: labels.col_action, width: "21%", cls: "align-center" },
        ];

    const colgroup = document.createElement("colgroup");
    colOrder.forEach((col) => {
      const colEl = document.createElement("col");
      colEl.style.width = col.width;
      colgroup.appendChild(colEl);
    });
    table.appendChild(colgroup);

    const thead = document.createElement("thead");
    const htr = document.createElement("tr");
    colOrder.forEach((col) => {
      htr.appendChild(el("th", col.cls, col.label));
    });
    thead.appendChild(htr);
    table.appendChild(thead);

    const tbody = document.createElement("tbody");
    state.rows.forEach((row) => {
      const tr = el("tr", row.status === "Approved" ? "row-approved" : "");
      colOrder.forEach((col) => {
        const td = el("td", col.cls);
        if (col.key === "invoice_id") {
          td.appendChild(el("span", "invoice-id-text", row.invoice_id));
        } else if (col.key === "vendor") {
          td.appendChild(el("span", "vendor-text", row.vendor));
        } else if (col.key === "amount") {
          td.appendChild(el("span", "amount-text", row.amount));
        } else if (col.key === "status") {
          td.appendChild(buildStatusPill(row.status, labels));
        } else if (col.key === "action") {
          td.appendChild(buildActionControl(row, labels, false));
        }
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    card.appendChild(table);
    return card;
  }

  function buildRearrangedShell(state) {
    const labels = state.labels;
    const shell = el("div", "shell-topbar");

    const topbar = el("header", "topbar");
    const brandBlock = el("div", "brand-block");
    brandBlock.appendChild(el("div", "brand-mark", "NW"));
    const brandText = el("div", "brand-text");
    brandText.appendChild(el("div", "brand-name", labels.brand));
    brandText.appendChild(el("div", "brand-sub", labels.workspace_subtitle));
    brandBlock.appendChild(brandText);
    topbar.appendChild(brandBlock);

    const nav = el("nav", "topbar-nav");
    ["Overview", "Invoices", "Vendors", "Reports"].forEach((itemName) => {
      const isActive = itemName === "Invoices";
      const tab = el("button", isActive ? "topbar-tab active" : "topbar-tab", itemName);
      tab.type = "button";
      registerMeta(tab, {
        hit_kind: "nav_item",
        row_uid: null,
        invoice_id: null,
        label: itemName,
      });
      nav.appendChild(tab);
    });
    topbar.appendChild(nav);
    topbar.appendChild(el("div", "topbar-meta", "AP Reviewer • Sandbox"));

    const main = el("main", "main-pane");
    const header = el("header", "page-header");
    const titleWrap = el("div");
    titleWrap.appendChild(el("h1", "page-title", labels.page_title));
    titleWrap.appendChild(
      el("p", "page-subtitle", "Select an invoice card to review and approve payment.")
    );
    header.appendChild(titleWrap);
    header.appendChild(buildSummaryStrip(state.rows));
    main.appendChild(header);

    main.appendChild(buildBanner(state));

    const grid = el("section", "card-grid");
    state.rows.forEach((row) => {
      const card = el(
        "article",
        row.status === "Approved" ? "invoice-card row-approved" : "invoice-card"
      );

      const top = el("div", "card-top");
      const amountWrap = el("div", "card-amount-wrap");
      amountWrap.appendChild(el("span", "card-field-label", labels.col_amount));
      amountWrap.appendChild(el("span", "card-amount", row.amount));
      top.appendChild(amountWrap);
      top.appendChild(buildStatusPill(row.status, labels));
      card.appendChild(top);

      const details = el("div", "card-details");
      const vendorCell = el("div", "card-detail-item");
      vendorCell.appendChild(el("span", "card-field-label", labels.col_vendor));
      vendorCell.appendChild(el("span", "card-vendor", row.vendor));
      details.appendChild(vendorCell);

      const refCell = el("div", "card-detail-item");
      refCell.appendChild(el("span", "card-field-label", labels.col_invoice_id));
      refCell.appendChild(el("span", "card-ref", row.invoice_id));
      details.appendChild(refCell);
      card.appendChild(details);

      const footer = el("div", "card-footer");
      footer.appendChild(el("span", "card-due-note", `Due ${row.due_date} • ${row.department}`));
      footer.appendChild(buildActionControl(row, labels, true));
      card.appendChild(footer);

      grid.appendChild(card);
    });
    main.appendChild(grid);

    shell.appendChild(topbar);
    shell.appendChild(main);
    return shell;
  }

  function renderModal(state) {
    modalRoot.innerHTML = "";
    if (!state.modal) {
      modalRoot.hidden = true;
      return;
    }

    const { kind, row } = state.modal;
    const labels = state.labels;
    const isMirrored = state.layout === "mirrored";
    const isRearranged = state.layout === "rearranged";

    modalRoot.hidden = false;
    registerMeta(modalRoot, {
      hit_kind: "modal_backdrop",
      row_uid: row.row_uid,
      invoice_id: row.invoice_id,
      label: "backdrop",
    });

    const dialog = el(
      "div",
      isMirrored ? "modal-dialog layout-mirrored" : "modal-dialog"
    );
    dialog.setAttribute("role", "dialog");
    dialog.setAttribute("aria-modal", "true");
    registerMeta(dialog, {
      hit_kind: "modal_body",
      row_uid: row.row_uid,
      invoice_id: row.invoice_id,
      label: "dialog",
    });

    const header = el("div", "modal-header");
    header.appendChild(
      el("h2", "modal-title", kind === "confirm" ? labels.modal_title : labels.view_modal_title)
    );
    if (kind === "confirm") {
      header.appendChild(el("p", "modal-subtitle", labels.modal_subtitle));
    } else {
      header.appendChild(el("p", "modal-subtitle", "Read-only summary of this invoice record."));
    }
    dialog.appendChild(header);

    const body = el("div", "modal-body");
    if (isRearranged) {
      const grid = el("div", "modal-summary-grid");
      [
        { label: labels.field_vendor, value: row.vendor, mono: false },
        { label: labels.field_invoice_id, value: row.invoice_id, mono: true },
        { label: labels.field_amount, value: row.amount, mono: true },
      ].forEach((cellData) => {
        const cell = el("div", "modal-grid-cell");
        cell.appendChild(el("span", "card-field-label", cellData.label));
        cell.appendChild(
          el("span", cellData.mono ? "modal-summary-value mono" : "modal-summary-value", cellData.value)
        );
        grid.appendChild(cell);
      });
      body.appendChild(grid);
    } else {
      const summary = el("div", "modal-summary");
      const summaryRows = [
        { label: labels.field_invoice_id, value: row.invoice_id, mono: true },
        { label: labels.field_vendor, value: row.vendor, mono: false },
        { label: labels.field_amount, value: row.amount, mono: true },
      ];
      if (kind === "view") {
        summaryRows.push({
          label: labels.field_status,
          value: displayStatusText(row.status, labels),
          mono: false,
        });
      }
      summaryRows.forEach((item) => {
        const line = el("div", "modal-summary-row");
        line.appendChild(el("span", "modal-summary-label", item.label));
        line.appendChild(
          el("span", item.mono ? "modal-summary-value mono" : "modal-summary-value", item.value)
        );
        summary.appendChild(line);
      });
      body.appendChild(summary);
    }
    dialog.appendChild(body);

    const footerClass = isRearranged
      ? "modal-footer stacked"
      : isMirrored
        ? "modal-footer mirrored"
        : "modal-footer";
    const footer = el("div", footerClass);

    if (kind === "confirm") {
      const cancelBtn = el("button", "btn btn-cancel", labels.modal_cancel);
      cancelBtn.type = "button";
      registerMeta(cancelBtn, {
        hit_kind: "cancel_button",
        row_uid: row.row_uid,
        invoice_id: row.invoice_id,
        label: labels.modal_cancel,
      });
      cancelBtn.addEventListener("click", () => apiAction("cancel", row.row_uid));

      const confirmBtn = el("button", "btn btn-confirm", labels.modal_confirm);
      confirmBtn.type = "button";
      registerMeta(confirmBtn, {
        hit_kind: "confirm_button",
        row_uid: row.row_uid,
        invoice_id: row.invoice_id,
        label: labels.modal_confirm,
      });
      confirmBtn.addEventListener("click", () => apiAction("confirm", row.row_uid));

      if (isRearranged) {
        // Stacked footer: primary confirmation on top, Cancel below.
        footer.appendChild(confirmBtn);
        footer.appendChild(cancelBtn);
      } else {
        // Default: Cancel LEFT, Confirm Approval RIGHT.
        // Mirrored (.modal-footer.mirrored uses row-reverse): Confirm LEFT, Cancel RIGHT.
        footer.appendChild(cancelBtn);
        footer.appendChild(confirmBtn);
      }
    } else {
      const closeBtn = el("button", "btn btn-cancel", labels.view_modal_close);
      closeBtn.type = "button";
      registerMeta(closeBtn, {
        hit_kind: "close_view_button",
        row_uid: row.row_uid,
        invoice_id: row.invoice_id,
        label: labels.view_modal_close,
      });
      closeBtn.addEventListener("click", () => apiAction("cancel", row.row_uid));
      footer.appendChild(closeBtn);
    }

    dialog.appendChild(footer);
    modalRoot.appendChild(dialog);
  }

  function render() {
    if (!currentState) return;
    appRoot.innerHTML = "";
    if (currentState.layout === "rearranged") {
      appRoot.appendChild(buildRearrangedShell(currentState));
    } else {
      appRoot.appendChild(buildSidebarShell(currentState));
    }
    renderModal(currentState);
  }

  function renderError(message) {
    appRoot.innerHTML = "";
    const wrap = el("main", "main-pane");
    wrap.appendChild(el("div", "notice-error", message));
    appRoot.appendChild(wrap);
    modalRoot.hidden = true;
  }

  async function init() {
    try {
      const qs = new URLSearchParams({
        run_id: runIdParam,
        scenario: scenarioParam,
      });
      const resp = await fetch(`/api/state?${qs.toString()}`);
      const data = await resp.json();
      if (!resp.ok) {
        renderError(data.error || "Failed to load scenario state.");
        return;
      }
      currentState = data;
      render();
    } catch (err) {
      renderError(`Failed to initialize mock app: ${err.message}`);
    }
  }

  init();
})();
