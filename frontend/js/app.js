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

  // Handle Login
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
      window.location.href = "pages/customer-dashboard.html";
    } catch (err) {
      showAlert(authAlert, "Cannot reach backend server. Make sure Uvicorn is running.");
    }
  });

  // Handle Registration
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
  const user = getStoredUser();

  if (!token || !user) {
    window.location.href = "../index.html";
  }

  document.getElementById("userGreeting").textContent = `${user.full_name} (${user.role})`;

  document.getElementById("logoutBtn").addEventListener("click", () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user_info");
    window.location.href = "../index.html";
  });

  const ticketAlert = document.getElementById("ticketAlert");
  const categorySelect = document.getElementById("ticketCategory");
  const myTicketsList = document.getElementById("myTicketsList");

  // Load Categories Dropdown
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

  // Load Customer's Submitted Tickets
  async function loadMyTickets() {
    try {
      const res = await fetch(`${API_BASE}/tickets/my`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.status === 401) {
        window.location.href = "../index.html";
        return;
      }
      const tickets = await res.json();

      if (tickets.length === 0) {
        myTicketsList.innerHTML = `<p style="color: var(--text-muted); font-size: 0.9rem;">No tickets submitted yet. Use the form on the left to create your first ticket.</p>`;
        return;
      }

      myTicketsList.innerHTML = tickets
        .map((t) => {
          const statusClass =
            t.status === "Resolved" || t.status === "Closed"
              ? "badge-resolved"
              : "badge-open";
          const createdDate = new Date(t.created_at).toLocaleDateString();

          return `
            <div class="ticket-item">
              <div class="ticket-header">
                <span class="ticket-title">#${t.id} — ${escapeHtml(t.title)}</span>
                <span class="badge ${statusClass}">${t.status}</span>
              </div>
              <p class="ticket-desc">${escapeHtml(t.description)}</p>
              <div class="ticket-meta">
                <span class="badge badge-ember">${escapeHtml(t.category_name)}</span>
                <span class="badge">Priority: ${t.priority}</span>
                <span>Submitted: ${createdDate}</span>
              </div>
            </div>
          `;
        })
        .join("");
    } catch (err) {
      myTicketsList.innerHTML = `<p style="color: var(--danger-text); font-size: 0.9rem;">Error loading tickets. Ensure backend server is running.</p>`;
    }
  }

  // Submit New Ticket with Validation
  ticketForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearAlert(ticketAlert);

    const title = document.getElementById("ticketTitle").value.trim();
    const description = document.getElementById("ticketDescription").value.trim();
    const priority = document.getElementById("ticketPriority").value;
    const rawCat = categorySelect.value;
    const category_id = rawCat ? parseInt(rawCat, 10) : null;

    if (title.length < 5) {
      showAlert(ticketAlert, "Issue summary must be at least 5 characters.");
      return;
    }
    if (description.length < 10) {
      showAlert(ticketAlert, "Please provide at least 10 characters in the description.");
      return;
    }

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

  // Initial load
  loadCategories();
  loadMyTickets();
}

function escapeHtml(str) {
  if (!str) return "";
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
