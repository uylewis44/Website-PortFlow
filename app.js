const projects = [
  { id: 1, title: "Nova — Brand Identity", category: "Branding", author: "Nguyễn Minh Huyền", initials: "MH", likes: 248, image: "https://images.unsplash.com/photo-1634942537034-2531766767d1?auto=format&fit=crop&w=900&q=85" },
  { id: 2, title: "SafeSpace Mobile App", category: "UI/UX", author: "Huỳnh Thùy Như", initials: "HN", likes: 192, image: "https://images.unsplash.com/photo-1558655146-d09347e92766?auto=format&fit=crop&w=900&q=85" },
  { id: 3, title: "Orbit — 3D Type Study", category: "3D", author: "Nguyễn Thành Uy", initials: "NU", likes: 318, image: "https://images.unsplash.com/photo-1618005198919-d3d4b5a92ead?auto=format&fit=crop&w=900&q=85" },
  { id: 4, title: "Motion Title Sequence", category: "Video", author: "Mika Studio", initials: "MS", likes: 156, image: "https://images.unsplash.com/photo-1536240478700-b869070f9279?auto=format&fit=crop&w=900&q=85" },
  { id: 5, title: "Botanic Editorial", category: "Illustration", author: "Linh Nguyễn", initials: "LN", likes: 223, image: "https://images.unsplash.com/photo-1547891654-e66ed7ebb968?auto=format&fit=crop&w=900&q=85" },
  { id: 6, title: "FinTech Dashboard", category: "UI/UX", author: "Trần Cẩm Tú", initials: "TC", likes: 287, image: "https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=900&q=85" }
];

const API_BASE = "";
const authToken = localStorage.getItem("portflow_token");

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  const token = localStorage.getItem("portflow_token");
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.error || "Yêu cầu không thành công");
  return body;
}

async function syncBackendData() {
  try {
    const [portfolioResult, freelancerResult] = await Promise.all([
      api("/api/portfolios"),
      api("/api/freelancers")
    ]);
    if (portfolioResult.items?.length) {
      projects.splice(0, projects.length, ...portfolioResult.items.map((item, index) => ({
        id: item.id,
        title: item.title,
        category: item.category,
        author: item.author,
        initials: item.initials,
        likes: item.likes,
        image: item.image
      })));
      renderProjects();
    }
    if (freelancerResult.items?.length) {
      freelancers.splice(0, freelancers.length, ...freelancerResult.items.map(item => ({
        id: item.id,
        name: item.name,
        role: item.role,
        initials: item.initials,
        color: ["#e7e3ff", "#ffdfd2", "#d8e8ff", "#e7efb8"][item.id % 4],
        image: `https://i.pravatar.cc/300?u=${encodeURIComponent(item.name)}`
      })));
      renderFreelancers();
    }
  } catch (_) {
    // Static demo data remains available when the backend is offline.
  }
}

const freelancers = [
  { id: 1, name: "Nguyễn Minh Huyền", role: "Brand Designer", initials: "MH", color: "#e7e3ff", image: "https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&w=300&q=80" },
  { id: 2, name: "Nguyễn Thành Uy", role: "3D & Motion Designer", initials: "NU", color: "#ffdfd2", image: "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&w=300&q=80" },
  { id: 3, name: "Huỳnh Thùy Như", role: "UI/UX Designer", initials: "HN", color: "#d8e8ff", image: "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=300&q=80" },
  { id: 4, name: "Trần Cẩm Tú", role: "Illustrator & Artist", initials: "TC", color: "#e7efb8", image: "https://images.unsplash.com/photo-1531123897727-8f129e1688ce?auto=format&fit=crop&w=300&q=80" }
];

const projectGrid = document.getElementById("projectGrid");
const freelancerGrid = document.getElementById("freelancerGrid");
const detailPanel = document.getElementById("detailPanel");
const modalBackdrop = document.getElementById("modalBackdrop");
const authModal = document.getElementById("authModal");

function getStoredUser() {
  try {
    return JSON.parse(localStorage.getItem("portflow_user") || "null");
  } catch (_) {
    return null;
  }
}

function isAuthenticated() {
  return Boolean(localStorage.getItem("portflow_token") && getStoredUser());
}

function updateAccountUI() {
  const user = getStoredUser();
  const loginButton = document.getElementById("loginButton");
  const signupButton = document.getElementById("signupButton");
  const adminNav = document.getElementById("adminNav");
  if (user && isAuthenticated()) {
    loginButton.textContent = "Tài khoản";
    signupButton.textContent = "Đăng xuất";
    signupButton.className = "outline-button";
    if (adminNav) adminNav.style.display = user.role === "admin" ? "block" : "none";
  } else {
    loginButton.textContent = "Đăng nhập";
    signupButton.textContent = "Bắt đầu";
    signupButton.className = "primary-button";
    if (adminNav) adminNav.style.display = "none";
  }
}

updateAccountUI();
closeAuth();

async function verifyStoredSession() {
  if (!isAuthenticated()) return;
  try {
    const result = await api("/api/me");
    localStorage.setItem("portflow_user", JSON.stringify(result.item));
    updateAccountUI();
  } catch (_) {
    localStorage.removeItem("portflow_token");
    localStorage.removeItem("portflow_user");
    updateAccountUI();
  }
}

verifyStoredSession();

function renderProjects(filter = "all") {
  const filtered = filter === "all" ? projects : projects.filter(p => p.category === filter);
  projectGrid.innerHTML = filtered.map(project => `
    <article class="project-card" data-project="${project.id}">
      <div class="project-cover">
        <img src="${project.image}" alt="${project.title}" />
        <span class="project-badge">${project.category}</span>
      </div>
      <div class="project-info">
        <span class="project-avatar">${project.initials}</span>
        <div><h3>${project.title}</h3><p>${project.author}</p></div>
        <span class="project-likes">♡ ${project.likes}</span>
      </div>
    </article>
  `).join("");
}

function renderFreelancers(query = "") {
  const normalized = query.trim().toLowerCase();
  const filtered = freelancers.filter(f => `${f.name} ${f.role}`.toLowerCase().includes(normalized));
  freelancerGrid.innerHTML = filtered.map(f => `
    <article class="freelancer-card">
      <img class="avatar-large" style="background:${f.color}" src="${escapeHtml(f.image)}" alt="${escapeHtml(f.name)}" />
      <h3>${escapeHtml(f.name)}</h3>
      <p>${escapeHtml(f.role)}</p>
      <div class="freelancer-card-actions">
        <button class="profile-button" type="button" data-profile-id="${Number(f.id)}">Xem hồ sơ</button>
        <button class="hire-button" type="button" data-name="${escapeHtml(f.name)}">Liên hệ</button>
      </div>
    </article>
  `).join("");
}

renderProjects();
renderFreelancers();
syncBackendData();
syncTasks();

async function syncTasks() {
  if (!isAuthenticated() || getStoredUser()?.role !== "freelancer") return;
  try {
    const result = await api("/api/tasks");
    const cards = [...document.querySelectorAll(".task-card")];
    result.items.forEach(task => {
      const card = cards.find(item => item.querySelector("h3")?.textContent === task.title);
      if (card) {
        card.dataset.taskId = task.id;
      }
    });
  } catch (_) {}
}

const adminTabs = {
  overview: { endpoint: "overview", eyebrow: "TỔNG QUAN", title: "Quản trị PortFrame" },
  users: { endpoint: "users", eyebrow: "TÀI KHOẢN", title: "Quản lý người dùng" },
  moderation: { endpoint: "portfolios", eyebrow: "NỘI DUNG", title: "Kiểm duyệt Portfolio" },
  projects: { endpoint: "projects", eyebrow: "VẬN HÀNH", title: "Dự án & Escrow" },
  disputes: { endpoint: "disputes", eyebrow: "HỖ TRỢ", title: "Tranh chấp" },
  payouts: { endpoint: "payouts", eyebrow: "TÀI CHÍNH", title: "Yêu cầu rút tiền" }
};
let activeAdminTab = "overview";

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, character => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    "\"": "&quot;",
    "'": "&#39;"
  })[character]);
}

function adminTable(headers, rows, emptyMessage) {
  if (!rows.length) return `<p class="admin-empty">${escapeHtml(emptyMessage)}</p>`;
  return `
    <div class="admin-table-wrap">
      <table class="data-table admin-table">
        <thead><tr>${headers.map(header => `<th>${escapeHtml(header)}</th>`).join("")}</tr></thead>
        <tbody>${rows.join("")}</tbody>
      </table>
    </div>
  `;
}

function adminStatus(value) {
  const labels = {
    active: "Đang hoạt động",
    suspended: "Đã khóa",
    public: "Công khai",
    private: "Đang ẩn",
    paused: "Tạm dừng",
    completed: "Hoàn tất",
    open: "Đang mở",
    resolved: "Đã xử lý",
    pending: "Chờ duyệt",
    approved: "Đã duyệt",
    rejected: "Từ chối",
    holding: "Đang giữ",
    released: "Đã giải ngân",
    none: "Chưa có"
  };
  return labels[value] || value || "—";
}

function adminAction(action, id, value, label, disabled = false) {
  return `<button class="admin-action" data-admin-action="${action}" data-id="${Number(id)}" data-value="${escapeHtml(value)}" ${disabled ? "disabled" : ""}>${escapeHtml(label)}</button>`;
}

function renderAdminView(tab, result) {
  const view = document.getElementById("adminView");
  const esc = escapeHtml;
  if (tab === "overview") {
    document.getElementById("adminStats").hidden = false;
    document.getElementById("adminUserCount").textContent = result.users ?? 0;
    document.getElementById("adminFreelancerCount").textContent = result.freelancers ?? 0;
    document.getElementById("adminProjectCount").textContent = result.projects ?? 0;
    document.getElementById("adminEscrowTotal").textContent =
      `${Number(result.escrowTotal || 0).toLocaleString("vi-VN")} ₫`;
    const recentUsers = (result.recentUsers || []).map(user => `
      <tr>
        <td><b>${esc(user.name)}</b><small class="admin-subtext">${esc(user.email)}</small></td>
        <td>${esc(user.role)}</td>
        <td>${esc(adminStatus(user.status))}</td>
      </tr>
    `);
    const recentPortfolios = (result.recentPortfolios || []).map(item => `
      <tr>
        <td><b>${esc(item.title)}</b><small class="admin-subtext">${esc(item.author || "Chưa rõ tác giả")} · ${esc(item.category)}</small></td>
        <td>${esc(adminStatus(item.visibility))}</td>
        <td>${adminAction("portfolio-visibility", item.id, item.visibility === "public" ? "private" : "public", item.visibility === "public" ? "Ẩn" : "Hiện")}</td>
      </tr>
    `);
    view.innerHTML = `
      <div class="admin-panels">
        <section><div class="panel-heading"><div><p class="eyebrow">NGƯỜI DÙNG</p><h3>Tài khoản mới</h3></div><button class="admin-action" data-admin-tab="users">Xem tất cả</button></div>
          ${adminTable(["Tài khoản", "Vai trò", "Trạng thái"], recentUsers, "Chưa có tài khoản.")}
        </section>
        <section><div class="panel-heading"><div><p class="eyebrow">PORTFOLIO</p><h3>Nội dung gần đây</h3></div><button class="admin-action" data-admin-tab="moderation">Kiểm duyệt</button></div>
          ${adminTable(["Tác phẩm", "Trạng thái", "Thao tác"], recentPortfolios, "Chưa có Portfolio.")}
        </section>
      </div>
    `;
    return;
  }

  document.getElementById("adminStats").hidden = true;
  const items = result.items || [];
  if (tab === "users") {
    view.innerHTML = adminTable(["Tài khoản", "Vai trò", "Trạng thái", "Ngày tham gia", "Thao tác"], items.map(user => `
      <tr>
        <td><b>${esc(user.name)}</b><small class="admin-subtext">${esc(user.email)}</small></td>
        <td>${esc(user.role)}</td>
        <td>${esc(adminStatus(user.status))}</td>
        <td>${esc(user.created_at)}</td>
        <td>${adminAction("user-status", user.id, user.status === "active" ? "suspended" : "active", user.status === "active" ? "Khóa" : "Mở khóa", user.id === getStoredUser()?.id)}</td>
      </tr>
    `), "Chưa có tài khoản trong hệ thống.");
  } else if (tab === "moderation") {
    view.innerHTML = adminTable(["Tác phẩm", "Tác giả", "Lĩnh vực", "Trạng thái", "Thao tác"], items.map(item => `
      <tr>
        <td><b>${esc(item.title)}</b></td>
        <td>${esc(item.author || "Chưa rõ tác giả")}</td>
        <td>${esc(item.category)}</td>
        <td>${esc(adminStatus(item.visibility))}</td>
        <td>${adminAction("portfolio-visibility", item.id, item.visibility === "public" ? "private" : "public", item.visibility === "public" ? "Ẩn tác phẩm" : "Đăng công khai")}</td>
      </tr>
    `), "Chưa có tác phẩm để kiểm duyệt.");
  } else if (tab === "projects") {
    view.innerHTML = adminTable(["Dự án", "Tiến độ", "Escrow", "Trạng thái", "Thao tác"], items.map(project => `
      <tr>
        <td><b>${esc(project.title)}</b></td>
        <td>${Number(project.progress) || 0}%</td>
        <td>${Number(project.escrow_amount || 0).toLocaleString("vi-VN")} ₫<small class="admin-subtext">${esc(adminStatus(project.escrow_status))}</small></td>
        <td>${esc(adminStatus(project.status))}</td>
        <td class="admin-actions">
          ${project.status === "active" ? adminAction("project-status", project.id, "paused", "Tạm dừng") : ""}
          ${project.status === "paused" ? adminAction("project-status", project.id, "active", "Tiếp tục") : ""}
          ${project.status !== "completed" ? adminAction("project-status", project.id, "completed", "Hoàn tất") : ""}
        </td>
      </tr>
    `), "Chưa có dự án trong hệ thống.");
  } else if (tab === "disputes") {
    view.innerHTML = adminTable(["Dự án", "Người gửi", "Nội dung", "Trạng thái", "Thao tác"], items.map(dispute => `
      <tr>
        <td><b>${esc(dispute.project_title)}</b></td>
        <td>${esc(dispute.reporter)}</td>
        <td>${esc(dispute.reason)}</td>
        <td>${esc(adminStatus(dispute.status))}</td>
        <td>${dispute.status === "open" ? adminAction("dispute-status", dispute.id, "resolved", "Đánh dấu đã xử lý") : esc(dispute.resolution || "—")}</td>
      </tr>
    `), "Không có tranh chấp cần xử lý.");
  } else {
    view.innerHTML = adminTable(["Freelancer", "Số tiền", "Trạng thái", "Ngày gửi", "Thao tác"], items.map(payout => `
      <tr>
        <td><b>${esc(payout.freelancer)}</b></td>
        <td>${Number(payout.amount || 0).toLocaleString("vi-VN")} ₫</td>
        <td>${esc(adminStatus(payout.status))}</td>
        <td>${esc(payout.created_at)}</td>
        <td class="admin-actions">
          ${payout.status === "pending" ? adminAction("payout-status", payout.id, "approved", "Duyệt") : ""}
          ${payout.status === "pending" ? adminAction("payout-status", payout.id, "rejected", "Từ chối") : ""}
        </td>
      </tr>
    `), "Không có yêu cầu rút tiền đang chờ.");
  }
}

async function loadAdminView(tab = activeAdminTab) {
  if (!adminTabs[tab]) return;
  activeAdminTab = tab;
  const section = adminTabs[tab];
  document.getElementById("adminSectionEyebrow").textContent = section.eyebrow;
  document.getElementById("adminSectionTitle").textContent = section.title;
  document.querySelectorAll(".admin-side-link").forEach(button => {
    button.classList.toggle("active", button.dataset.adminTab === tab);
  });
  document.getElementById("adminView").innerHTML = '<p class="admin-empty">Đang tải dữ liệu...</p>';
  try {
    const result = await api(`/api/admin/${section.endpoint}`);
    renderAdminView(tab, result);
  } catch (error) {
    document.getElementById("adminView").innerHTML =
      `<div class="admin-error"><p>${escapeHtml(error.message)}</p><button class="admin-action" data-admin-action="retry">Thử lại</button></div>`;
  }
}

function customerProjectStatus(status) {
  return ({
    active: "Đang thực hiện",
    paused: "Đang tạm dừng",
    completed: "Đã hoàn thành"
  })[status] || status || "Chưa cập nhật";
}

function renderCustomerProjects(items) {
  const list = document.getElementById("customerProjectList");
  if (!items.length) {
    list.innerHTML = `
      <div class="customer-project-empty">
        <h3>Bạn chưa có dự án đang thực hiện</h3>
        <p>Các dự án đã ký hợp đồng sẽ xuất hiện tại đây để bạn theo dõi tiến độ.</p>
        <button class="primary-button" data-customer-action="explore">Khám phá Portfolio</button>
      </div>
    `;
    return;
  }

  const taskLabels = {
    todo: "Chưa bắt đầu",
    doing: "Đang thực hiện",
    review: "Chờ bạn xem",
    done: "Hoàn thành"
  };
  list.innerHTML = items.map(project => {
    const progress = Math.max(0, Math.min(100, Number(project.progress) || 0));
    const tasks = (project.tasks || []).map(task => `
      <li class="customer-project-task">
        <span><b>${escapeHtml(task.title)}</b><small>${escapeHtml(task.category || "")}</small></span>
        <span class="customer-task-status ${escapeHtml(task.status)}">${escapeHtml(taskLabels[task.status] || task.status)}</span>
      </li>
    `).join("");
    return `
      <article class="customer-project-card">
        <div class="customer-project-heading">
          <div><p class="eyebrow">DỰ ÁN CỦA BẠN</p><h3>${escapeHtml(project.title)}</h3></div>
          <span class="customer-project-status ${escapeHtml(project.status)}">${escapeHtml(customerProjectStatus(project.status))}</span>
        </div>
        <div class="customer-progress-label"><span>Tiến độ tổng thể</span><b>${progress}%</b></div>
        <div class="customer-progress-track"><i style="width:${progress}%"></i></div>
        <h4>Các hạng mục công việc</h4>
        ${tasks ? `<ul class="customer-project-tasks">${tasks}</ul>` : '<p class="customer-project-empty-task">Freelancer chưa cập nhật hạng mục công việc.</p>'}
      </article>
    `;
  }).join("");
}

async function loadCustomerProjects() {
  const list = document.getElementById("customerProjectList");
  list.innerHTML = '<p class="customer-project-loading">Đang tải tiến độ dự án...</p>';
  try {
    const result = await api("/api/customer/projects");
    renderCustomerProjects(result.items || []);
  } catch (error) {
    list.innerHTML = `
      <div class="customer-project-empty customer-project-error">
        <p>${escapeHtml(error.message)}</p>
        <button class="outline-button" data-customer-action="retry">Thử tải lại</button>
      </div>
    `;
  }
}

let activePublicFreelancerId = null;

function renderPublicFreelancerProfile(profile, publicProjects) {
  const container = document.getElementById("publicFreelancerProfile");
  const socials = [
    ["LinkedIn", profile.linkedin_url],
    ["Behance", profile.behance_url],
    ["Dribbble", profile.dribbble_url],
    ["Instagram", profile.instagram_url]
  ].filter(([, url]) => url);
  const socialMarkup = socials.length
    ? socials.map(([label, url]) => `<a href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">${label}</a>`).join("")
    : '<p class="public-profile-empty">Freelancer chưa thêm liên kết mạng xã hội công khai.</p>';
  const projectsMarkup = publicProjects.length
    ? `<div class="public-portfolio-grid">${publicProjects.map(project => `
        <article class="public-portfolio-card">
          ${project.image
            ? `<img src="${escapeHtml(project.image)}" alt="${escapeHtml(project.title)}" />`
            : '<div class="public-portfolio-placeholder">Portfolio</div>'}
          <div class="public-portfolio-copy">
            <small>${escapeHtml(project.category)}</small>
            <h3>${escapeHtml(project.title)}</h3>
            <p>${escapeHtml(project.description || "")}</p>
          </div>
        </article>
      `).join("")}</div>`
    : '<p class="public-profile-empty">Freelancer chưa có dự án công khai.</p>';

  container.innerHTML = `
    <button class="profile-back-button" type="button" data-profile-action="back">← Danh sách Freelancer</button>
    <div class="public-profile-content">
      <header class="public-profile-header">
        <div class="public-profile-avatar">${escapeHtml(profile.initials || "F")}</div>
        <div>
          <p class="eyebrow">HỒ SƠ FREELANCER CÔNG KHAI</p>
          <h1>${escapeHtml(profile.name)}</h1>
          <p class="public-profile-field">${escapeHtml(profile.field || "Chưa cập nhật lĩnh vực")}</p>
          ${profile.bio ? `<p class="public-profile-bio">${escapeHtml(profile.bio)}</p>` : ""}
        </div>
      </header>
      <section class="public-profile-panel">
        <div class="public-profile-panel-heading"><h2>Mạng xã hội</h2></div>
        <div class="public-profile-socials">${socialMarkup}</div>
      </section>
      <section class="public-profile-panel">
        <div class="public-profile-panel-heading">
          <h2>Dự án công khai</h2>
          <span>${publicProjects.length} dự án</span>
        </div>
        ${projectsMarkup}
      </section>
    </div>
  `;
}

async function loadPublicFreelancerProfile() {
  const container = document.getElementById("publicFreelancerProfile");
  const freelancerId = activePublicFreelancerId;
  container.innerHTML = `
    <button class="profile-back-button" type="button" data-profile-action="back">← Danh sách Freelancer</button>
    <p class="public-profile-loading">Đang tải hồ sơ Freelancer...</p>
  `;
  try {
    const result = await api(`/api/freelancers/${freelancerId}`);
    if (freelancerId !== activePublicFreelancerId) return;
    renderPublicFreelancerProfile(result.item, result.projects || []);
  } catch (error) {
    if (freelancerId !== activePublicFreelancerId) return;
    container.innerHTML = `
      <button class="profile-back-button" type="button" data-profile-action="back">← Danh sách Freelancer</button>
      <p class="public-profile-error">${escapeHtml(error.message)}</p>
    `;
  }
}

function openFreelancerProfile(id) {
  const freelancerId = Number(id);
  if (!Number.isInteger(freelancerId) || freelancerId < 1) {
    showToast("Không tìm thấy hồ sơ Freelancer");
    return;
  }
  activePublicFreelancerId = freelancerId;
  showPage("freelancerProfile");
}

function showPage(page) {
  if (page === "account" && !isAuthenticated()) {
    openAuth(false);
    showToast("Vui lòng đăng nhập để cập nhật tài khoản");
    return;
  }
  if (page === "projects" && !isAuthenticated()) {
    openAuth(false);
    showToast("Vui lòng đăng nhập để truy cập Dự án");
    return;
  }
  if (page === "projects" && getStoredUser()?.role === "admin") {
    showPage("admin");
    return;
  }
  if (page === "admin") {
    const user = getStoredUser();
    if (!isAuthenticated() || user?.role !== "admin") {
      showToast("Chỉ tài khoản Quản trị viên được truy cập");
      return;
    }
  }
  document.querySelectorAll(".page").forEach(el => el.classList.remove("active"));
  const activeNavigationPage = page === "freelancerProfile" ? "freelancers" : page;
  document.querySelectorAll(".nav-link").forEach(el => el.classList.toggle("active", el.dataset.page === activeNavigationPage));
  document.getElementById(`${page}Page`)?.classList.add("active");
  if (page === "admin") loadAdminView("overview");
  if (page === "projects") {
    const customerView = document.getElementById("customerProjectsView");
    const freelancerView = document.querySelector("#projectsPage .dashboard-shell");
    const isCustomer = getStoredUser()?.role === "customer";
    customerView.hidden = !isCustomer;
    freelancerView.hidden = isCustomer;
    if (isCustomer) loadCustomerProjects();
  }
  if (page === "account") loadAccountProfile();
  if (page === "freelancerProfile") loadPublicFreelancerProfile();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

async function loadAccountProfile() {
  const status = document.getElementById("accountProfileStatus");
  status.textContent = "Đang tải hồ sơ...";
  try {
    const { item } = await api("/api/profile");
    const roleLabels = {
      customer: "Khách hàng",
      freelancer: "Freelancer",
      admin: "Quản trị viên"
    };
    document.getElementById("accountRoleBadge").textContent = roleLabels[item.role] || item.role;
    document.getElementById("accountRoleDescription").textContent = item.role === "admin"
      ? "Quản trị viên chỉ có thể cập nhật họ tên và email."
      : "Thông tin hồ sơ, liên hệ và thanh toán của bạn.";

    document.querySelectorAll("[data-account-section]").forEach(section => {
      const key = section.dataset.accountSection;
      const visible = item.role === "freelancer"
        || (item.role === "customer" && ["contact", "payments", "password"].includes(key));
      section.hidden = !visible;
      if (section.tagName === "FIELDSET") section.disabled = !visible;
      section.querySelectorAll("input,button").forEach(control => {
        control.disabled = !visible;
      });
    });

    const form = document.getElementById("accountProfileForm");
    [...form.elements].forEach(control => {
      if (control.name && Object.prototype.hasOwnProperty.call(item, control.name)) {
        control.value = item[control.name] ?? "";
      }
    });
    status.textContent = "";
  } catch (error) {
    status.textContent = error.message;
  }
}

document.querySelectorAll("[data-page]").forEach(button => {
  button.addEventListener("click", () => showPage(button.dataset.page));
});

document.querySelectorAll(".admin-side-link").forEach(button => {
  button.addEventListener("click", () => loadAdminView(button.dataset.adminTab));
});

document.getElementById("adminView").addEventListener("click", async event => {
  const tabButton = event.target.closest("[data-admin-tab]");
  if (tabButton) {
    loadAdminView(tabButton.dataset.adminTab);
    return;
  }
  const button = event.target.closest("[data-admin-action]");
  if (!button) return;
  if (button.dataset.adminAction === "retry") {
    loadAdminView();
    return;
  }

  const actions = {
    "user-status": { section: "users", field: "status" },
    "portfolio-visibility": { section: "portfolios", field: "visibility" },
    "project-status": { section: "projects", field: "status" },
    "dispute-status": { section: "disputes", field: "status" },
    "payout-status": { section: "payouts", field: "status" }
  };
  const action = actions[button.dataset.adminAction];
  if (!action) return;
  button.disabled = true;
  try {
    await api(`/api/admin/${action.section}/${button.dataset.id}/${action.field}`, {
      method: "PUT",
      body: JSON.stringify({ [action.field]: button.dataset.value })
    });
    if (action.section === "portfolios") await syncBackendData();
    showToast("Đã cập nhật nội dung quản trị");
    await loadAdminView();
  } catch (error) {
    button.disabled = false;
    showToast(error.message);
  }
});

document.getElementById("customerProjectsView").addEventListener("click", event => {
  const button = event.target.closest("[data-customer-action]");
  if (!button) return;
  if (button.dataset.customerAction === "explore") showPage("home");
  if (button.dataset.customerAction === "retry") loadCustomerProjects();
});

document.querySelectorAll(".filter-chip").forEach(button => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".filter-chip").forEach(el => el.classList.remove("active"));
    button.classList.add("active");
    renderProjects(button.dataset.filter);
  });
});

document.getElementById("freelancerSearch").addEventListener("input", event => renderFreelancers(event.target.value));

function openProject(id) {
  const project = projects.find(p => p.id === Number(id));
  if (!project) return;
  detailPanel.innerHTML = `
    <div class="detail-hero">
      <img src="${project.image}" alt="${project.title}" />
      <button class="detail-close" aria-label="Đóng">×</button>
    </div>
    <div class="detail-body">
      <span class="eyebrow">${project.category}</span>
      <h2>${project.title}</h2>
      <p>Bộ tác phẩm được xây dựng với định hướng trực quan rõ ràng, hiện đại và nhất quán trên từng điểm chạm của thương hiệu.</p>
      <div class="detail-author">
        <span class="project-avatar">${project.initials}</span>
        <div><b>${project.author}</b><span>Đang nhận dự án mới</span></div>
        <span>♡ ${project.likes}</span>
      </div>
      <div class="detail-actions">
        <button class="outline-button" id="saveProject">Lưu tác phẩm</button>
        <button class="primary-button" id="hireButton">Gửi yêu cầu</button>
      </div>
    </div>
  `;
  detailPanel.classList.add("active");
  modalBackdrop.classList.add("active");
  detailPanel.setAttribute("aria-hidden", "false");
  detailPanel.querySelector(".detail-close").addEventListener("click", closeDetail);
  document.getElementById("saveProject").addEventListener("click", () => showToast("Đã lưu tác phẩm"));
  document.getElementById("hireButton").addEventListener("click", () => openRequest(project));
}

function closeDetail() {
  detailPanel.classList.remove("active");
  modalBackdrop.classList.remove("active");
  detailPanel.setAttribute("aria-hidden", "true");
}

document.getElementById("projectGrid").addEventListener("click", event => {
  const card = event.target.closest("[data-project]");
  if (card) openProject(card.dataset.project);
});

document.querySelector(".art-grid").addEventListener("click", event => {
  const card = event.target.closest("[data-project]");
  if (card) openProject(card.dataset.project);
});

modalBackdrop.addEventListener("click", () => {
  closeDetail();
  closeAuth();
});

function openAuth(signup = false) {
  authModal.classList.add("active");
  modalBackdrop.classList.add("active");
  authModal.setAttribute("aria-hidden", "false");
  setAuthMode(signup);
}

function closeAuth() {
  authModal.classList.remove("active");
  modalBackdrop.classList.remove("active");
  authModal.setAttribute("aria-hidden", "true");
  const form = document.getElementById("authForm");
  form?.reset();
}

function setAuthMode(signup) {
  document.getElementById("authTitle").textContent = signup ? "Tạo tài khoản" : "Đăng nhập";
  document.getElementById("authSubmitButton").textContent = signup ? "Đăng ký" : "Đăng nhập";
  document.getElementById("authName").parentElement.style.display = signup ? "flex" : "none";
  const confirmPasswordLabel = document.getElementById("confirmPasswordLabel");
  confirmPasswordLabel.style.display = signup ? "flex" : "none";
  document.getElementById("confirmPassword").required = signup;
  const roleSelector = document.getElementById("roleSelector");
  roleSelector.style.display = signup ? "block" : "none";
  document.querySelector(".auth-switch").innerHTML = signup
    ? 'Đã có tài khoản? <button id="authSwitch">Đăng nhập</button>'
    : 'Chưa có tài khoản? <button id="authSwitch">Đăng ký</button>';
  document.getElementById("authSwitch").addEventListener("click", () => setAuthMode(!signup));
}

document.querySelectorAll("[data-role-signup]").forEach(button => {
  button.addEventListener("click", () => {
    openAuth(true);
    const role = button.dataset.roleSignup;
    const radio = document.querySelector(`#roleSelector input[value="${role}"]`);
    if (radio) radio.checked = true;
  });
});

document.getElementById("loginButton").addEventListener("click", () => {
  if (isAuthenticated()) {
    showPage("account");
  } else {
    openAuth(false);
  }
});
document.getElementById("signupButton").addEventListener("click", () => {
  if (isAuthenticated()) {
    localStorage.removeItem("portflow_token");
    localStorage.removeItem("portflow_user");
    localStorage.removeItem("portflow_request_draft");
    sessionStorage.clear();
    updateAccountUI();
    closeAuth();
    showPage("home");
    showToast("Đã đăng xuất");
  } else {
    openAuth(true);
  }
});
document.querySelector("[data-close-auth]").addEventListener("click", closeAuth);

document.getElementById("authForm").addEventListener("submit", event => {
  event.preventDefault();
  const form = event.currentTarget;
  const data = Object.fromEntries(new FormData(form));
  const isSignup = document.getElementById("authTitle").textContent === "Tạo tài khoản";
  if (isSignup && data.password !== data.confirm_password) {
    showToast("Mật khẩu nhập lại không khớp");
    document.getElementById("confirmPassword").focus();
    return;
  }
  api(isSignup ? "/api/auth/register" : "/api/auth/login", {
    method: "POST",
    body: JSON.stringify(data)
  }).then(result => {
    localStorage.setItem("portflow_token", result.token);
    localStorage.setItem("portflow_user", JSON.stringify(result.user));
    closeAuth();
    showToast(isSignup ? "Tạo tài khoản thành công" : "Đăng nhập thành công");
    updateAccountUI();
    if (result.user.role === "freelancer") {
      syncTasks();
      syncBackendData();
    }
  }).catch(error => showToast(error.message));
});

document.getElementById("accountProfileForm").addEventListener("submit", async event => {
  event.preventDefault();
  const status = document.getElementById("accountProfileStatus");
  status.textContent = "";
  try {
    const result = await api("/api/profile", {
      method: "PUT",
      body: JSON.stringify(Object.fromEntries(new FormData(event.currentTarget)))
    });
    localStorage.setItem("portflow_user", JSON.stringify(result.item));
    updateAccountUI();
    if (result.item.role === "freelancer") syncBackendData();
    status.textContent = "Thông tin tài khoản đã được cập nhật.";
  } catch (error) {
    status.textContent = error.message;
  }
});

document.getElementById("accountPasswordForm").addEventListener("submit", async event => {
  event.preventDefault();
  const form = event.currentTarget;
  const data = Object.fromEntries(new FormData(form));
  const status = document.getElementById("accountPasswordStatus");
  status.textContent = "";
  if (data.new_password !== data.confirm_password) {
    status.textContent = "Mật khẩu mới nhập lại không khớp.";
    form.elements.confirm_password.focus();
    return;
  }
  try {
    const result = await api("/api/profile/password", {
      method: "POST",
      body: JSON.stringify(data)
    });
    form.reset();
    status.textContent = result.message;
  } catch (error) {
    status.textContent = error.message;
  }
});

freelancerGrid.addEventListener("click", event => {
  const profileButton = event.target.closest("[data-profile-id]");
  if (profileButton) {
    openFreelancerProfile(profileButton.dataset.profileId);
    return;
  }
  const button = event.target.closest(".hire-button");
  if (button) openRequest({ title: `Dự án cùng ${button.dataset.name}`, author: button.dataset.name });
});

document.getElementById("publicFreelancerProfile").addEventListener("click", event => {
  if (event.target.closest("[data-profile-action='back']")) showPage("freelancers");
});

function openRequest(project) {
  closeDetail();
  detailPanel.innerHTML = `
    <div class="detail-body" style="padding-top:80px">
      <button class="detail-close" style="position:absolute" aria-label="Đóng">×</button>
      <p class="eyebrow">GỬI YÊU CẦU</p>
      <h2>${escapeHtml(project.title)}</h2>
      <p>Điền thông tin dự án để bắt đầu thương lượng với freelancer.</p>
      <form id="requestForm" class="auth-form" style="padding:20px 0">
        <label>Tên dự án <input name="name" required placeholder="Ví dụ: Bộ nhận diện thương hiệu" /></label>
        <label>Mô tả <textarea name="description" required placeholder="Mục tiêu, phong cách và yêu cầu..." style="min-height:110px;border:1px solid var(--line);border-radius:8px;padding:12px;font:inherit"></textarea></label>
        <label>Ngân sách <select name="budget" style="height:42px;border:1px solid var(--line);border-radius:8px;padding:0 10px"><option>10 – 20 triệu</option><option>20 – 40 triệu</option><option>Trên 40 triệu</option></select></label>
        <label>Thời hạn <input name="deadline" type="date" required /></label>
        <button class="primary-button full" type="submit">Gửi yêu cầu</button>
      </form>
    </div>
  `;
  detailPanel.classList.add("active");
  modalBackdrop.classList.add("active");
  detailPanel.querySelector(".detail-close").addEventListener("click", closeDetail);
  document.getElementById("requestForm").addEventListener("submit", event => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget));
    api("/api/requests", {
      method: "POST",
      body: JSON.stringify(data)
    }).then(() => {
      closeDetail();
      showToast("Yêu cầu đã được gửi đến freelancer");
    }).catch(error => showToast(error.message));
  });
}

function showToast(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.add("active");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.remove("active"), 2600);
}

document.getElementById("notificationButton").addEventListener("click", () => showToast("Bạn có 3 cập nhật dự án mới"));

document.addEventListener("keydown", event => {
  if (event.key === "Escape") {
    closeDetail();
    closeAuth();
  }
});

document.querySelectorAll(".task-card").forEach(card => {
  card.addEventListener("dragstart", () => card.classList.add("dragging"));
  card.addEventListener("dragend", () => card.classList.remove("dragging"));
  card.addEventListener("dblclick", () => showToast("Đã mở chi tiết công việc"));
});

document.querySelectorAll(".kanban-column").forEach(column => {
  column.addEventListener("dragover", event => event.preventEvent?.() || event.preventDefault());
  column.addEventListener("drop", event => {
    event.preventDefault();
    const card = document.querySelector(".task-card.dragging");
    if (card) {
      column.appendChild(card);
      const status = column.dataset.status;
      if (card.dataset.taskId) {
        api(`/api/tasks/${card.dataset.taskId}/status`, {
          method: "PUT",
          body: JSON.stringify({ status })
        }).then(() => showToast("Đã cập nhật trạng thái công việc"))
          .catch(error => showToast(error.message));
      } else {
        showToast("Đã cập nhật trạng thái công việc");
      }
    }
  });
});

const boardElement = document.getElementById("board");
const originalBoardMarkup = boardElement ? boardElement.innerHTML : "";

function bindKanbanInteractions() {
  document.querySelectorAll(".task-card").forEach(card => {
    card.addEventListener("dragstart", () => card.classList.add("dragging"));
    card.addEventListener("dragend", () => card.classList.remove("dragging"));
  });
  document.querySelectorAll(".kanban-column").forEach(column => {
    column.addEventListener("dragover", event => event.preventDefault());
    column.addEventListener("drop", event => {
      event.preventDefault();
      const card = document.querySelector(".task-card.dragging");
      if (card) {
        column.appendChild(card);
        const status = column.dataset.status;
        if (card.dataset.taskId) {
          api(`/api/tasks/${card.dataset.taskId}/status`, {
            method: "PUT",
            body: JSON.stringify({ status })
          }).then(() => showToast("Đã cập nhật trạng thái công việc"))
            .catch(error => showToast(error.message));
        } else {
          showToast("Đã cập nhật trạng thái công việc");
        }
      }
    });
  });
}

function switchProjectTab(tab) {
  if (!isAuthenticated()) {
    openAuth(false);
    showToast("Vui lòng đăng nhập để truy cập dự án");
    return;
  }

  document.querySelectorAll(".side-link").forEach(link => {
    link.classList.toggle("active", link.dataset.projectTab === tab);
  });

  if (tab === "board") {
    boardElement.className = "board";
    boardElement.innerHTML = originalBoardMarkup;
    bindKanbanInteractions();
    syncTasks();
    return;
  }

  boardElement.className = "dashboard-view";
  if (tab === "messages") {
    boardElement.innerHTML = `
      <div class="dashboard-panel">
        <div class="panel-heading"><div><p class="eyebrow">TRAO ĐỔI</p><h3>Tin nhắn dự án</h3></div><button class="primary-button" id="newMessageButton">Tin nhắn mới</button></div>
        <div class="chat-layout">
          <div class="chat-list">
            <button class="chat-contact active"><span class="avatar violet">HN</span><div><b>Nguyễn Minh Huyền</b><small>Đã gửi bản nháp mới</small></div><time>10:30</time></button>
            <button class="chat-contact"><span class="avatar coral">TC</span><div><b>Trần Cẩm Tú</b><small>Cảm ơn, mình đã nhận</small></div><time>Hôm qua</time></button>
          </div>
          <div class="chat-window">
            <div class="chat-bubble freelancer">Mình đã tải lên bản mockup mới. Bạn xem giúp nhé!</div>
            <div class="chat-bubble customer">Cảm ơn bạn. Mình sẽ xem và gửi phản hồi trong hôm nay.</div>
            <form class="chat-compose" id="chatCompose"><input aria-label="Tin nhắn" placeholder="Nhập tin nhắn..." /><button type="submit">Gửi</button></form>
          </div>
        </div>
      </div>
    `;
  } else if (tab === "payments") {
    boardElement.innerHTML = `
      <div class="dashboard-panel">
        <div class="panel-heading"><div><p class="eyebrow">TÀI CHÍNH</p><h3>Thanh toán</h3></div><button class="primary-button" id="depositButton">Thanh toán cọc</button></div>
        <div class="payment-summary">
          <div><span>Tổng hợp đồng</span><b>12.000.000 ₫</b></div>
          <div><span>Đã thanh toán</span><b>6.000.000 ₫</b></div>
          <div><span>Còn lại</span><b>6.000.000 ₫</b></div>
        </div>
        <table class="data-table"><thead><tr><th>Giao dịch</th><th>Hình thức</th><th>Trạng thái</th><th>Số tiền</th></tr></thead><tbody>
          <tr><td>Thanh toán đặt cọc</td><td>VNPay</td><td><span class="status success">Thành công</span></td><td>6.000.000 ₫</td></tr>
          <tr><td>Nghiệm thu dự án</td><td>MoMo</td><td><span class="status pending">Chờ thanh toán</span></td><td>6.000.000 ₫</td></tr>
        </tbody></table>
      </div>
    `;
  } else {
    boardElement.innerHTML = `
      <div class="dashboard-panel">
        <div class="panel-heading"><div><p class="eyebrow">HỒ SƠ DỰ ÁN</p><h3>Tệp tin</h3></div><button class="primary-button" id="uploadButton">Tải tệp lên</button></div>
        <div class="file-grid">
          <div class="file-card"><span class="file-icon">PDF</span><div><b>Hợp đồng dự án.pdf</b><small>2.4 MB • 24 Th12</small></div></div>
          <div class="file-card"><span class="file-icon image">JPG</span><div><b>Logo-mockup-v2.jpg</b><small>8.1 MB • Hôm nay</small></div></div>
          <div class="file-card"><span class="file-icon zip">ZIP</span><div><b>Source-brand-kit.zip</b><small>42 MB • Chờ bàn giao</small></div></div>
        </div>
      </div>
    `;
  }

  boardElement.querySelector("form")?.addEventListener("submit", event => {
    event.preventDefault();
    event.currentTarget.querySelector("input").value = "";
    showToast("Đã gửi tin nhắn");
  });
  ["newMessageButton", "depositButton", "uploadButton"].forEach(id => {
    boardElement.querySelector(`#${id}`)?.addEventListener("click", () => showToast("Tính năng đang được kết nối"));
  });
}

document.querySelectorAll(".side-link").forEach(link => {
  link.addEventListener("click", () => switchProjectTab(link.dataset.projectTab));
});
