const API_BASE = "http://127.0.0.1:8000";

function showAlert(el, message, type = "error") {
  if (!el) return;
  el.textContent = message;
  el.className = `alert ${type}`;
}

function clearAlert(el) {
  if (!el) return;
  el.textContent = "";
  el.className = "alert";
}

function getToken() {
  return localStorage.getItem("access_token");
}

function getStoredUser() {
  const raw = localStorage.getItem("user_info");
  return raw ? JSON.parse(raw) : null;
}

function escapeHtml(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// ==========================================
// 1. AUTH PAGE LOGIC (index.html)
// ==========================================
const loginForm = document.getElementById("loginForm");
const registerForm = document.getElementById("registerForm");

if (loginForm && registerForm) {
  const tabLogin = document.getElementById("tabLogin");
  const tabRegister = document.getElementById("tabRegister");
  const authAlert = document.getElementById("authAlert");

  tabLogin.addEventListener("click", () => {
    tabLogin.classList.add("active");
    tabRegister.classList.remove("active");
    loginForm.classList.remove("hidden");
    registerForm.classList.add("hidden");
    clearAlert(authAlert);
  });

  tabRegister.addEventListener("click", () => {
    tabRegister.classList.add("active");
    tabLogin.classList.remove("active");
    registerForm.classList.remove("hidden");
    loginForm.classList.add("hidden");
    clearAlert(authAlert);
  });

  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearAlert(authAlert);

    const email = document.getElementById("loginEmail").value.trim();
    const password = document.getElementById("loginPassword").value;

    try {
      const res = await fetch(`${API_BASE}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const data = await res.json();

      if (!res.ok) {
        showAlert(authAlert, data.detail || "Invalid email or password.");
        return;
      }

      localStorage.setItem("access_token", data.access_token);
      localStorage.setItem("user_info", JSON.stringify(data.user));

      // Route based on user role
      if (data.user.role === "admin") {
        window.location.href = "pages/admin-dashboard.html";
      } else if (data.user.role === "agent") {
        window.location.href = "pages/agent-dashboard.html";
      } else {
        window.location.href = "pages/customer-dashboard.html";
      }
    } catch (err) {
      showAlert(authAlert, "Cannot reach backend server. Make sure Uvicorn is running.");
    }
  });

  registerForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearAlert(authAlert);

    const full_name = document.getElementById("regName").value.trim();
    const email = document.getElementById("regEmail").value.trim();
    const department = document.getElementById("regDept").value.trim();
    const password = document.getElementById("regPassword").value;

    if (full_name.length < 2 || password.length < 6) {
      showAlert(authAlert, "Please enter a valid name and a password of at least 6 characters.");
      return;
    }

    try {
      const res = await fetch(`${API_BASE}/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          full_name,
          email,
          department,
          password,
          role: "customer",
        }),
      });
      const data = await res.json();

      if (!res.ok) {
        showAlert(authAlert, data.detail || "Registration failed.");
        return;
      }

      showAlert(authAlert, "Account created! You can now sign in.", "success");
      registerForm.reset();
      tabLogin.click();
    } catch (err) {
      showAlert(authAlert, "Cannot reach backend server. Make sure Uvicorn is running.");
    }
  });
}

// ==========================================
// 2. CUSTOMER DASHBOARD LOGIC
// ==========================================
const ticketForm = document.getElementById("ticketForm");

if (ticketForm) {
  const token = getToken();
  let user = getStoredUser();

  if (!token || !user) {
    window.location.href = "../index.html";
  }

  const greetingEl = document.getElementById("userGreeting");
  greetingEl.textContent = `${user.full_name} (${user.role})`;

  document.getElementById("logoutBtn").addEventListener("click", () => {
    localStorage.clear();
    window.location.href = "../index.html";
  });

  const ticketAlert = document.getElementById("ticketAlert");
  const categorySelect = document.getElementById("ticketCategory");
  const myTicketsList = document.getElementById("myTicketsList");

  // Ticket Conversation Modal Elements
  const custTicketModal = document.getElementById("customerTicketModal");
  const custCommentThread = document.getElementById("custCommentThread");
  const custCommentAlert = document.getElementById("custCommentAlert");
  let myTicketsCache = [];
  let activeCustomerTicketId = null;

  async function loadCategories() {
    try {
      const res = await fetch(`${API_BASE}/tickets/categories`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) return;
      const categories = await res.json();
      categories.forEach((cat) => {
        const option = document.createElement("option");
        option.value = cat.id;
        option.textContent = cat.name;
        categorySelect.appendChild(option);
      });
    } catch (err) {
      console.error("Failed to load categories:", err);
    }
  }

  async function loadMyTickets() {
    try {
      const res = await fetch(`${API_BASE}/tickets/my`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.status === 401) {
        window.location.href = "../index.html";
        return;
      }
      myTicketsCache = await res.json();

      if (myTicketsCache.length === 0) {
        myTicketsList.innerHTML = `<p style="color: var(--text-muted); font-size: 0.9rem;">No tickets submitted yet.</p>`;
        return;
      }

      myTicketsList.innerHTML = myTicketsCache
        .map((t) => {
          const statusClass =
            t.status === "Resolved" || t.status === "Closed" ? "badge-resolved" : "badge-open";
          const createdDate = new Date(t.created_at).toLocaleDateString();
          return `
            <div class="ticket-item" data-cust-id="${t.id}" style="cursor: pointer;">
              <div class="ticket-header">
                <span class="ticket-title">#${t.id} — ${escapeHtml(t.title)}</span>
                <span class="badge ${statusClass}">${t.status}</span>
              </div>
              <p class="ticket-desc">${escapeHtml(t.description)}</p>
              <div class="ticket-meta">
                <span class="badge badge-ember">${escapeHtml(t.category_name)}</span>
                <span class="badge">Priority: ${t.priority}</span>
                <span>Submitted: ${createdDate}</span>
                <span style="margin-left: auto; color: var(--ember-primary);">View & Reply →</span>
              </div>
            </div>
          `;
        })
        .join("");

      document.querySelectorAll("[data-cust-id]").forEach((card) => {
        card.addEventListener("click", () => {
          const id = parseInt(card.getAttribute("data-cust-id"), 10);
          openCustomerTicketModal(id);
        });
      });
    } catch (err) {
      myTicketsList.innerHTML = `<p style="color: var(--danger-text); font-size: 0.9rem;">Error loading tickets.</p>`;
    }
  }

  async function openCustomerTicketModal(ticketId) {
    const ticket = myTicketsCache.find((t) => t.id === ticketId);
    if (!ticket) return;

    activeCustomerTicketId = ticketId;
    clearAlert(custCommentAlert);
    document.getElementById("custModalTitle").textContent = `#${ticket.id} — ${ticket.title}`;
    document.getElementById("custModalMeta").textContent = `Status: ${ticket.status} • Priority: ${ticket.priority} • Category: ${ticket.category_name}`;
    document.getElementById("custModalDesc").textContent = ticket.description;

    custTicketModal.classList.remove("hidden");
    await loadCustomerComments(ticketId);
  }

  async function loadCustomerComments(ticketId) {
    try {
      const res = await fetch(`${API_BASE}/tickets/${ticketId}/comments`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) return;
      const comments = await res.json();

      if (comments.length === 0) {
        custCommentThread.innerHTML = `<p style="color: var(--text-muted); font-size: 0.85rem;">No replies yet. Our support team will respond shortly.</p>`;
        return;
      }

      custCommentThread.innerHTML = comments
        .map(
          (c) => `
          <div class="comment-box">
            <div class="comment-meta">
              <span><strong>${escapeHtml(c.author_name)}</strong> (${c.author_role})</span>
              <span>${new Date(c.created_at).toLocaleString()}</span>
            </div>
            <div>${escapeHtml(c.comment)}</div>
          </div>
        `
        )
        .join("");
    } catch (err) {
      custCommentThread.innerHTML = `<p style="color: var(--danger-text); font-size: 0.85rem;">Could not load comments.</p>`;
    }
  }

  document.getElementById("closeCustTicketModal").addEventListener("click", () => {
    custTicketModal.classList.add("hidden");
    activeCustomerTicketId = null;
  });

  document.getElementById("custCommentForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!activeCustomerTicketId) return;
    clearAlert(custCommentAlert);

    const input = document.getElementById("custCommentInput");
    const commentText = input.value.trim();
    if (!commentText) return;

    try {
      const res = await fetch(`${API_BASE}/tickets/${activeCustomerTicketId}/comments`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ comment: commentText, is_internal: false }),
      });

      if (!res.ok) {
        const errData = await res.json();
        showAlert(custCommentAlert, errData.detail || "Failed to post reply.");
        return;
      }

      input.value = "";
      await loadCustomerComments(activeCustomerTicketId);
    } catch (err) {
      showAlert(custCommentAlert, "Network error while sending reply.");
    }
  });

  // Profile & Password Modal Logic
  const profileModal = document.getElementById("profileModal");
  const profileAlert = document.getElementById("profileAlert");

  document.getElementById("openProfileBtn").addEventListener("click", () => {
    clearAlert(profileAlert);
    document.getElementById("profName").value = user.full_name;
    document.getElementById("profDept").value = user.department || "";
    profileModal.classList.remove("hidden");
  });

  document.getElementById("closeProfileModal").addEventListener("click", () => {
    profileModal.classList.add("hidden");
  });

  document.getElementById("profileUpdateForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    clearAlert(profileAlert);

    const full_name = document.getElementById("profName").value.trim();
    const department = document.getElementById("profDept").value.trim();

    try {
      const res = await fetch(`${API_BASE}/users/me`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ full_name, department }),
      });
      const data = await res.json();

      if (!res.ok) {
        showAlert(profileAlert, data.detail || "Failed to update profile.");
        return;
      }

      user = data;
      localStorage.setItem("user_info", JSON.stringify(user));
      greetingEl.textContent = `${user.full_name} (${user.role})`;
      showAlert(profileAlert, "Profile updated!", "success");
    } catch (err) {
      showAlert(profileAlert, "Network error updating profile.");
    }
  });

  document.getElementById("passwordChangeForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    clearAlert(profileAlert);

    const current_password = document.getElementById("currPass").value;
    const new_password = document.getElementById("newPass").value;

    try {
      const res = await fetch(`${API_BASE}/users/me/password`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ current_password, new_password }),
      });
      const data = await res.json();

      if (!res.ok) {
        showAlert(profileAlert, data.detail || "Password update failed.");
        return;
      }

      document.getElementById("passwordChangeForm").reset();
      showAlert(profileAlert, "Password changed successfully!", "success");
    } catch (err) {
      showAlert(profileAlert, "Network error changing password.");
    }
  });

  // Submit New Ticket
  ticketForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearAlert(ticketAlert);

    const title = document.getElementById("ticketTitle").value.trim();
    const description = document.getElementById("ticketDescription").value.trim();
    const priority = document.getElementById("ticketPriority").value;
    const rawCat = categorySelect.value;
    const category_id = rawCat ? parseInt(rawCat, 10) : null;

    try {
      const res = await fetch(`${API_BASE}/tickets/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ title, description, category_id, priority }),
      });
      const data = await res.json();

      if (!res.ok) {
        showAlert(ticketAlert, data.detail || "Could not submit ticket.");
        return;
      }

      showAlert(ticketAlert, `Ticket #${data.id} submitted successfully!`, "success");
      ticketForm.reset();
      loadMyTickets();
    } catch (err) {
      showAlert(ticketAlert, "Network error while submitting ticket.");
    }
  });

  document.getElementById("refreshTicketsBtn").addEventListener("click", loadMyTickets);
  loadCategories();
  loadMyTickets();
}



// ==========================================
// 3. AGENT DESK LOGIC (agent-dashboard.html)
// ==========================================
const agentTicketsList = document.getElementById("agentTicketsList");

if (agentTicketsList) {
  const token = getToken();
  const user = getStoredUser();

  if (!token || !user || (user.role !== "agent" && user.role !== "admin")) {
    window.location.href = "../index.html";
  }

  document.getElementById("agentGreeting").textContent = `${user.full_name} (${user.role})`;
  document.getElementById("logoutBtn").addEventListener("click", () => {
    localStorage.clear();
    window.location.href = "../index.html";
  });

  const filterSearch = document.getElementById("filterSearch");
  const filterStatus = document.getElementById("filterStatus");
  const filterPriority = document.getElementById("filterPriority");
  const filterCategory = document.getElementById("filterCategory");
  const updateCategory = document.getElementById("updateCategory");
  const updateAssignee = document.getElementById("updateAssignee");
  const agentAlert = document.getElementById("agentAlert");

  let currentTickets = [];
  let selectedTicketId = null;

  async function initAgentDropdowns() {
    try {
      const [catRes, agentRes] = await Promise.all([
        fetch(`${API_BASE}/tickets/categories`, { headers: { Authorization: `Bearer ${token}` } }),
        fetch(`${API_BASE}/tickets/agents`, { headers: { Authorization: `Bearer ${token}` } }),
      ]);

      if (catRes.ok) {
        const categories = await catRes.json();
        categories.forEach((c) => {
          filterCategory.innerHTML += `<option value="${c.id}">${escapeHtml(c.name)}</option>`;
          updateCategory.innerHTML += `<option value="${c.id}">${escapeHtml(c.name)}</option>`;
        });
      }    
              if (agentRes.ok) {
        const agents = await agentRes.json();
        agents.forEach((a) => {
          updateAssignee.innerHTML += `<option value="${a.id}">${escapeHtml(a.full_name)} (${a.role})</option>`;
        });
      }
    } catch (err) {
      console.error("Failed to load dropdowns:", err);
    }
  }

  async function loadAgentQueue() {
    const params = new URLSearchParams();
    if (filterSearch.value.trim()) params.append("search", filterSearch.value.trim());
    if (filterStatus.value) params.append("status", filterStatus.value);
    if (filterPriority.value) params.append("priority", filterPriority.value);
    if (filterCategory.value) params.append("category_id", filterCategory.value);

    try {
      const res = await fetch(`${API_BASE}/tickets/?${params.toString()}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) return;
      currentTickets = await res.json();

      if (currentTickets.length === 0) {
        agentTicketsList.innerHTML = `<p style="color: var(--text-muted); font-size: 0.9rem;">No tickets match your current filters.</p>`;
        return;
      }

      agentTicketsList.innerHTML = currentTickets
        .map((t) => {
          const statusClass =
            t.status === "Resolved" || t.status === "Closed" ? "badge-resolved" : "badge-open";
          const isSelected = t.id === selectedTicketId ? "selected" : "";
          return `
            <div class="ticket-item ticket-selectable ${isSelected}" data-id="${t.id}">
              <div class="ticket-header">
                <span class="ticket-title">#${t.id} — ${escapeHtml(t.title)}</span>
                <span class="badge ${statusClass}">${t.status}</span>
              </div>
              <p class="ticket-desc">${escapeHtml(t.description)}</p>
              <div class="ticket-meta">
                <span class="badge badge-ember">${escapeHtml(t.category_name)}</span>
                <span class="badge">Priority: ${t.priority}</span>
                <span>${t.assigned_to ? `Agent #${t.assigned_to}` : "Unassigned"}</span>
              </div>
            </div>
          `;
        })
        .join("");

      document.querySelectorAll(".ticket-selectable").forEach((card) => {
        card.addEventListener("click", () => {
          const id = parseInt(card.getAttribute("data-id"), 10);
          openTicketInspector(id);
        });
      });
    } catch (err) {
      agentTicketsList.innerHTML = `<p style="color: var(--danger-text); font-size: 0.9rem;">Error loading ticket queue.</p>`;
    }
  }

  async function openTicketInspector(ticketId) {
    selectedTicketId = ticketId;
    clearAlert(agentAlert);
    const ticket = currentTickets.find((t) => t.id === ticketId);
    if (!ticket) return;

    document.querySelectorAll(".ticket-selectable").forEach((el) => {
      el.classList.toggle("selected", parseInt(el.getAttribute("data-id"), 10) === ticketId);
    });

    document.getElementById("inspectorPlaceholder").classList.add("hidden");
    document.getElementById("inspectorContent").classList.remove("hidden");

    document.getElementById("detailTitle").textContent = `#${ticket.id} — ${ticket.title}`;
    const badge = document.getElementById("detailStatusBadge");
    badge.textContent = ticket.status;
    badge.className = `badge ${
      ticket.status === "Resolved" || ticket.status === "Closed" ? "badge-resolved" : "badge-open"
    }`;
    document.getElementById("detailMeta").textContent = `Created by Customer #${ticket.created_by} • ${new Date(
      ticket.created_at
    ).toLocaleString()}`;
    document.getElementById("detailDescription").textContent = ticket.description;

    document.getElementById("updateStatus").value = ticket.status;
    document.getElementById("updatePriority").value = ticket.priority;
    updateCategory.value = ticket.category_id || "";
    updateAssignee.value = ticket.assigned_to || "";

    await loadComments(ticketId);
    await loadAuditLogs(ticketId); 
  }

  async function loadComments(ticketId) {
    const thread = document.getElementById("commentThread");
    try {
      const res = await fetch(`${API_BASE}/tickets/${ticketId}/comments`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) return;
      const comments = await res.json();

      if (comments.length === 0) {
        thread.innerHTML = `<p style="color: var(--text-muted); font-size: 0.85rem;">No comments yet.</p>`;
        return;
      }

      thread.innerHTML = comments
        .map(
          (c) => `
          <div class="comment-box ${c.is_internal ? "internal" : ""}">
            <div class="comment-meta">
              <span><strong>${escapeHtml(c.author_name)}</strong> (${c.author_role})${
            c.is_internal ? " • Internal Note" : ""
          }</span>
              <span>${new Date(c.created_at).toLocaleString()}</span>
            </div>
            <div>${escapeHtml(c.comment)}</div>
          </div>
        `
        )
        .join("");
    } catch (err) {
      thread.innerHTML = `<p style="color: var(--danger-text); font-size: 0.85rem;">Failed to load comments.</p>`;
    }
  }

  async function loadAuditLogs(ticketId) {
    const logContainer = document.getElementById("auditLogThread");
    if (!logContainer) return;

    try {
      const res = await fetch(`${API_BASE}/tickets/${ticketId}/audit-logs`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) return;
      const logs = await res.json();

      if (logs.length === 0) {
        logContainer.innerHTML = `<p style="color: var(--text-muted); font-size: 0.85rem;">No audit records found.</p>`;
        return;
      }

      logContainer.innerHTML = logs
        .map(
          (l) => `
          <div class="comment-box" style="padding: 0.6rem 0.85rem;">
            <div class="comment-meta">
              <span><strong>${escapeHtml(l.action)}</strong> by ${escapeHtml(l.actor_name)}</span>
              <span>${new Date(l.created_at).toLocaleString()}</span>
            </div>
            <div style="font-size: 0.82rem; color: var(--text-muted);">
              ${l.old_value ? `${escapeHtml(l.old_value)} → ` : ""}<span style="color: var(--ember-primary);">${escapeHtml(l.new_value || "")}</span>
            </div>
          </div>
        `
        )
        .join("");
    } catch (err) {
      logContainer.innerHTML = `<p style="color: var(--danger-text); font-size: 0.85rem;">Failed to load audit logs.</p>`;
    }
  }


  document.getElementById("saveTicketChangesBtn").addEventListener("click", async () => {
    if (!selectedTicketId) return;
    clearAlert(agentAlert);

    const payload = {
      status: document.getElementById("updateStatus").value,
      priority: document.getElementById("updatePriority").value,
      category_id: updateCategory.value ? parseInt(updateCategory.value, 10) : null,
      assigned_to: updateAssignee.value ? parseInt(updateAssignee.value, 10) : null,
    };

    try {
      const res = await fetch(`${API_BASE}/tickets/${selectedTicketId}`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      });
      const data = await res.json();

      if (!res.ok) {
        showAlert(agentAlert, data.detail || "Failed to update ticket.");
        return;
      }

      showAlert(agentAlert, "Ticket updated and logged!", "success");
      await loadAgentQueue();
      await openTicketInspector(selectedTicketId);
    } catch (err) {
      showAlert(agentAlert, "Network error while saving updates.");
    }
  });

  document.getElementById("agentCommentForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!selectedTicketId) return;

    const commentText = document.getElementById("commentInput").value.trim();
    const isInternal = document.getElementById("internalNoteCheck").checked;
    if (!commentText) return;

    try {
      const res = await fetch(`${API_BASE}/tickets/${selectedTicketId}/comments`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ comment: commentText, is_internal: isInternal }),
      });

      if (res.ok) {
        document.getElementById("commentInput").value = "";
        document.getElementById("internalNoteCheck").checked = false;
        await loadComments(selectedTicketId);
      }
    } catch (err) {
      showAlert(agentAlert, "Failed to post comment.");
    }
  });

  [filterSearch, filterStatus, filterPriority, filterCategory].forEach((el) => {
    el.addEventListener("input", loadAgentQueue);
    el.addEventListener("change", loadAgentQueue);
  });
  document.getElementById("agentRefreshBtn").addEventListener("click", loadAgentQueue);

  initAgentDropdowns().then(loadAgentQueue);
}


// ==========================================
// 4. ADMIN CONSOLE LOGIC (Week 8)
// ==========================================
const slaForm = document.getElementById("slaForm");

if (slaForm) {
  const token = getToken();
  const user = getStoredUser();

  if (!token || !user || user.role !== "admin") {
    window.location.href = "../index.html";
  }

  document.getElementById("adminGreeting").textContent = `${user.full_name} (Admin)`;
  document.getElementById("logoutBtn").addEventListener("click", () => {
    localStorage.clear();
    window.location.href = "../index.html";
  });

  const slaAlert = document.getElementById("slaAlert");
  const catAlert = document.getElementById("catAlert");
  const userAdminAlert = document.getElementById("userAdminAlert");

  async function loadSLAPolicies() {
    const res = await fetch(`${API_BASE}/admin/sla-policies`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) return;
    const policies = await res.json();
    const listEl = document.getElementById("slaPoliciesList");

    listEl.innerHTML = policies.length
      ? policies
          .map(
            (p) => `
            <div class="ticket-item" style="padding: 0.75rem 1rem;">
              <div class="ticket-header">
                <span class="ticket-title">${p.priority} Priority</span>
                <span class="badge badge-ember">Warn @ ${p.warning_threshold_percent}%</span>
              </div>
              <div class="ticket-meta">
                <span>Response: ${p.target_response_hours}h</span>
                <span>Resolution: ${p.target_resolution_hours}h</span>
              </div>
            </div>`
          )
          .join("")
      : `<p style="color: var(--text-muted); font-size: 0.85rem;">No SLA policies configured yet.</p>`;
  }

  async function loadAdminCategories() {
    const res = await fetch(`${API_BASE}/tickets/categories`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) return;
    const categories = await res.json();
    document.getElementById("adminCategoriesList").innerHTML = categories
      .map((c) => `<span class="badge badge-ember">${escapeHtml(c.name)}</span>`)
      .join("");
  }

  async function loadAdminUsers() {
    const res = await fetch(`${API_BASE}/admin/users`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) return;
    const users = await res.json();
    const listEl = document.getElementById("adminUsersList");

    listEl.innerHTML = users
      .map(
        (u) => `
        <div class="ticket-item">
          <div class="ticket-header">
            <span class="ticket-title">${escapeHtml(u.full_name)}</span>
            <span class="badge ${u.is_active ? "badge-resolved" : "badge-open"}">${u.is_active ? "Active" : "Disabled"}</span>
          </div>
          <p class="ticket-desc" style="margin-bottom: 0.6rem;">${escapeHtml(u.email)} • Dept: ${escapeHtml(u.department || "N/A")}</p>
          <div style="display: flex; gap: 0.5rem; align-items: center;">
            <select data-role-user="${u.id}" style="padding: 0.35rem 0.5rem; font-size: 0.82rem;">
              <option value="customer" ${u.role === "customer" ? "selected" : ""}>Customer</option>
              <option value="agent" ${u.role === "agent" ? "selected" : ""}>Agent</option>
              <option value="admin" ${u.role === "admin" ? "selected" : ""}>Admin</option>
            </select>
            <select data-active-user="${u.id}" style="padding: 0.35rem 0.5rem; font-size: 0.82rem;">
              <option value="true" ${u.is_active ? "selected" : ""}>Active</option>
              <option value="false" ${!u.is_active ? "selected" : ""}>Disabled</option>
            </select>
            <button class="btn-outline" data-save-user="${u.id}" type="button">Save</button>
          </div>
        </div>`
      )
      .join("");

    document.querySelectorAll("[data-save-user]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        clearAlert(userAdminAlert);
        const id = btn.getAttribute("data-save-user");
        const role = document.querySelector(`[data-role-user="${id}"]`).value;
        const is_active = document.querySelector(`[data-active-user="${id}"]`).value === "true";

        const res = await fetch(`${API_BASE}/admin/users/${id}`, {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ role, is_active }),
        });
        const data = await res.json();
        if (!res.ok) {
          showAlert(userAdminAlert, data.detail || "Failed to update user.");
          return;
        }
        showAlert(userAdminAlert, `Updated ${data.full_name} (${data.role}).`, "success");
        loadAdminUsers();
      });
    });
  }

  slaForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearAlert(slaAlert);
    const payload = {
      priority: document.getElementById("slaPriority").value,
      target_response_hours: parseFloat(document.getElementById("slaRespHours").value),
      target_resolution_hours: parseFloat(document.getElementById("slaResHours").value),
      warning_threshold_percent: parseInt(document.getElementById("slaWarningPct").value, 10),
    };

    const res = await fetch(`${API_BASE}/admin/sla-policies`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      showAlert(slaAlert, data.detail || "Failed to save SLA policy.");
      return;
    }
    showAlert(slaAlert, `Saved SLA policy for ${data.priority} priority.`, "success");
    loadSLAPolicies();
  });

  document.getElementById("categoryForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    clearAlert(catAlert);
    const name = document.getElementById("catName").value.trim();
    const description = document.getElementById("catDesc").value.trim() || null;

    const res = await fetch(`${API_BASE}/admin/categories`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ name, description }),
    });
    const data = await res.json();
    if (!res.ok) {
      showAlert(catAlert, data.detail || "Failed to create category.");
      return;
    }
    showAlert(catAlert, `Category '${data.name}' added!`, "success");
    e.target.reset();
    loadAdminCategories();
  });

  document.getElementById("refreshUsersBtn").addEventListener("click", loadAdminUsers);
  loadSLAPolicies();
  loadAdminCategories();
  loadAdminUsers();
}
