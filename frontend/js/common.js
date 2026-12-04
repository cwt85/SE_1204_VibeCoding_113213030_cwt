const API_BASE = "";

function getCurrentUser() {
  try {
    return JSON.parse(localStorage.getItem("aero_user") || "null");
  } catch {
    return null;
  }
}

// 目前登入者是否為管理員（決定要不要顯示後台入口／後台畫面）
// 只影響畫面；真正擋修改的是後端的 require_admin
// 還要有 token：舊版登入存下的資料沒有通行證，後端一定會拒絕，視同未登入
function isAdmin() {
  const user = getCurrentUser();
  return Boolean(user && user.role === "admin" && user.token);
}

// 未登入或非管理員（例如訪客 guest）時，隱藏導覽列中連到後台的按鈕
function updateAdminNavLink() {
  document.querySelectorAll('.nav-bar a[href="/admin.html"]').forEach((link) => {
    link.hidden = !isAdmin(); // hidden = true 時瀏覽器不顯示該元素
  });
}

// 呼叫需要管理員權限的 API 時用的標頭：附上登入時拿到的通行證（token）
function authHeaders() {
  const user = getCurrentUser();
  const headers = { "Content-Type": "application/json" };
  if (user && user.token) {
    headers.Authorization = `Bearer ${user.token}`;
  }
  return headers;
}

// 後端回 401（沒登入／通行證失效）或 403（沒權限）時的共用處理
// 回傳 true 代表已處理，呼叫端就不用再顯示一般的錯誤訊息
function handleAuthError(res) {
  if (res.status === 401) {
    alert("登入已失效，請重新登入管理員帳號");
    localStorage.removeItem("aero_user"); // 清掉失效的登入資料
    window.location.reload();
    return true;
  }
  if (res.status === 403) {
    alert("沒有管理員權限，無法執行此操作");
    return true;
  }
  return false;
}

function renderUserPanel() {
  updateAdminNavLink(); // 每頁載入時都會呼叫 renderUserPanel，順便依身分顯示／隱藏後台按鈕

  const container = document.getElementById("user-panel");
  if (!container) return;

  const user = getCurrentUser();
  if (user) {
    container.innerHTML = `
      <span>登入中：<strong>${user.display_name}</strong> (${user.role})</span>
      <button type="button" id="btn-logout">登出</button>
    `;
    document.getElementById("btn-logout").addEventListener("click", () => {
      localStorage.removeItem("aero_user");
      window.location.reload();
    });
  } else {
    container.innerHTML = `
      <input type="text" id="login-user" placeholder="帳號" value="jack" />
      <input type="password" id="login-pass" placeholder="密碼" value="aero123" />
      <button type="button" id="btn-login">登入</button>
    `;
    document.getElementById("btn-login").addEventListener("click", async () => {
      const username = document.getElementById("login-user").value;
      const password = document.getElementById("login-pass").value;
      const res = await fetch(`${API_BASE}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        // [FIXED] 欄位名稱必須與後端 LoginRequest(username, password) 一致
        //         原本誤寫為 account，後端找不到 username 欄位而回傳 422
        body: JSON.stringify({ username, password }),
      });
      if (!res.ok) {
        const errData = await res.json();
        console.error("登入失敗 (DevTools 報錯):", res.status, errData);
        throw new Error(`登入 API 錯誤 (${res.status}): ${JSON.stringify(errData.detail)}`);
      }
      const userData = await res.json();
      localStorage.setItem("aero_user", JSON.stringify(userData));
      window.location.reload();
    });
  }
}
