/**
 * NeedWise - Enterprise Client Application Logic
 */

const API_BASE = '/api';

const state = {
  token: localStorage.getItem('needwise_auth_token') || null,
  user: JSON.parse(localStorage.getItem('needwise_user') || 'null'),
  currentSection: 'dashboard',
  summary: null,
  selectedWalletId: null,
  pendingUnlockWalletId: null,
  currentIcon: 'wallet',
  currentColor: '#10B981'
};

const formatCurrency = (amount) => {
  return '₹' + Number(amount || 0).toLocaleString('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  });
};

const ICON_MAP = {
  'wallet': '💼',
  'cart': '🛒',
  'shopping-bag': '🛍️',
  'home': '🏠',
  'film': '🎬',
  'coffee': '☕',
  'piggy-bank': '💰',
  'plane': '✈️',
  'heart-pulse': '🏥',
  'book': '📚'
};

// --- Secure API Client ---
const api = {
  getHeaders() {
    const headers = { 'Content-Type': 'application/json' };
    if (state.token) {
      headers['Authorization'] = `Bearer ${state.token}`;
    }
    return headers;
  },

  async get(endpoint) {
    const res = await fetch(`${API_BASE}${endpoint}`, {
      headers: this.getHeaders()
    });
    if (!res.ok) throw await res.json();
    return await res.json();
  },

  async post(endpoint, data) {
    const res = await fetch(`${API_BASE}${endpoint}`, {
      method: 'POST',
      headers: this.getHeaders(),
      body: JSON.stringify(data)
    });
    if (!res.ok) throw await res.json();
    return await res.json();
  },

  async patch(endpoint, data) {
    const res = await fetch(`${API_BASE}${endpoint}`, {
      method: 'PATCH',
      headers: this.getHeaders(),
      body: JSON.stringify(data)
    });
    if (!res.ok) throw await res.json();
    return await res.json();
  },

  async delete(endpoint) {
    const res = await fetch(`${API_BASE}${endpoint}`, {
      method: 'DELETE',
      headers: this.getHeaders()
    });
    if (!res.ok) throw await res.json();
    return await res.json();
  }
};

// --- Toast Notifications ---
function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  let icon = 'ℹ️';
  if (type === 'success') icon = '✅';
  if (type === 'error') icon = '🚨';

  toast.innerHTML = `<span>${icon}</span> <span>${message}</span>`;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    setTimeout(() => toast.remove(), 300);
  }, 4200);
}

// --- Authentication Flow ---
function checkAuthStatus() {
  const authPortal = document.getElementById('authPortal');
  const appLayout = document.getElementById('appLayout');

  if (state.token && state.user) {
    authPortal.style.display = 'none';
    appLayout.style.display = 'flex';

    const initials = state.user.name ? state.user.name.charAt(0).toUpperCase() : 'U';
    
    // Update all profile pills & cards
    ['navUserAvatar', 'topbarUserAvatar', 'profileBigAvatar'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.textContent = initials;
    });

    ['navUserName', 'topbarUserName', 'dropdownUserName', 'profileNameDisplay'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.textContent = state.user.name;
    });

    ['navUserEmail', 'dropdownUserEmail', 'profileEmailDisplay'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.textContent = state.user.email;
    });

    fetchDashboard();
  } else {
    authPortal.style.display = 'flex';
    appLayout.style.display = 'none';
  }
}

// User Dropdown Controller
function toggleUserDropdown(event) {
  if (event) event.stopPropagation();
  const menu = document.getElementById('userDropdownMenu');
  if (menu) menu.classList.toggle('active');
}

document.addEventListener('click', () => {
  const menu = document.getElementById('userDropdownMenu');
  if (menu) menu.classList.remove('active');
});

function switchAuthTab(mode) {
  const loginForm = document.getElementById('loginForm');
  const registerForm = document.getElementById('registerForm');
  const loginTab = document.getElementById('tabLoginBtn');
  const regTab = document.getElementById('tabRegisterBtn');

  if (mode === 'login') {
    loginForm.style.display = 'block';
    registerForm.style.display = 'none';
    loginTab.classList.add('active');
    regTab.classList.remove('active');
  } else {
    loginForm.style.display = 'none';
    registerForm.style.display = 'block';
    loginTab.classList.remove('active');
    regTab.classList.add('active');
  }
}

// Register Form Submit
document.getElementById('registerForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const name = document.getElementById('regName').value.trim();
  const email = document.getElementById('regEmail').value.trim();
  const password = document.getElementById('regPassword').value;
  const income = Number(document.getElementById('regIncome').value) || null;

  try {
    const res = await api.post('/auth/register', {
      name, email, password, monthly_income: income
    });
    setSession(res);
    showToast(res.message, 'success');
  } catch (err) {
    showToast(err.detail || 'Registration failed.', 'error');
  }
});

// Login Form Submit
document.getElementById('loginForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const email = document.getElementById('loginEmail').value.trim();
  const password = document.getElementById('loginPassword').value;

  try {
    const res = await api.post('/auth/login', { email, password });
    setSession(res);
    showToast(`Welcome back, ${res.name}!`, 'success');
  } catch (err) {
    showToast(err.detail || 'Login failed.', 'error');
  }
});

// Quick Guest / Demo Access
async function guestLogin() {
  try {
    const res = await api.post('/auth/login', {
      email: 'alex@needwise.app',
      password: 'demo123'
    });
    setSession(res);
    showToast('Logged in with Demo Account!', 'success');
  } catch (err) {
    // If not existing, trigger seed
    await api.post('/demo/seed', {});
    const retry = await api.post('/auth/login', { email: 'alex@needwise.app', password: 'demo123' });
    setSession(retry);
  }
}

function setSession(authData) {
  state.token = authData.token;
  state.user = { name: authData.name, email: authData.email, id: authData.user_id };
  localStorage.setItem('needwise_auth_token', authData.token);
  localStorage.setItem('needwise_user', JSON.stringify(state.user));
  checkAuthStatus();
}

async function logout() {
  try {
    await api.post('/auth/logout', {});
  } catch (e) {
    // ignore
  }
  state.token = null;
  state.user = null;
  localStorage.removeItem('needwise_auth_token');
  localStorage.removeItem('needwise_user');
  checkAuthStatus();
  showToast('Logged out securely.', 'info');
}

// --- Section Switching (Multi-View Router) ---
function navigateTo(sectionId) {
  state.currentSection = sectionId;

  document.querySelectorAll('.app-view').forEach(v => v.classList.remove('active'));
  document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));

  const targetView = document.getElementById(`view-${sectionId}`);
  const targetLink = document.getElementById(`nav-${sectionId}`);

  if (targetView) targetView.classList.add('active');
  if (targetLink) targetLink.classList.add('active');

  const titles = {
    'dashboard': 'Executive Dashboard',
    'wallets': 'Purpose Wallets Hub',
    'spend': 'Spend Terminal & Authorization',
    'ledger': 'Transactions & Ledger',
    'analytics': 'Financial Analytics & Insights',
    'vaults': 'Protected Savings Vaults',
    'profile': 'My Profile & Account Settings'
  };

  document.getElementById('breadcrumbTitle').textContent = titles[sectionId] || 'NeedWise';

  if (sectionId === 'analytics') {
    updateCharts(state.summary ? state.summary.wallets : []);
  }

  if (sectionId === 'profile' && state.user) {
    document.getElementById('editProfileName').value = state.user.name || '';
    document.getElementById('editProfileEmail').value = state.user.email || '';
    document.getElementById('editProfileIncome').value = state.summary ? state.summary.total_income : '';
    
    if (state.summary) {
      document.getElementById('profileWalletsCount').textContent = `${state.summary.wallets.length} Purpose Wallets`;
      document.getElementById('profileIncomeDisplay').textContent = formatCurrency(state.summary.total_income);
    }
  }
}

// Edit Profile Form Submission
document.getElementById('editProfileForm')?.addEventListener('submit', async (e) => {
  e.preventDefault();
  const name = document.getElementById('editProfileName').value.trim();
  const email = document.getElementById('editProfileEmail').value.trim();
  const income = Number(document.getElementById('editProfileIncome').value);
  const password = document.getElementById('editProfilePassword').value;

  try {
    const payload = { name, email, monthly_income: income };
    if (password && password.length >= 4) {
      payload.new_password = password;
    }

    const updated = await api.put ? await api.put('/auth/profile', payload) : await fetch(`${API_BASE}/auth/profile`, {
      method: 'PUT',
      headers: api.getHeaders(),
      body: JSON.stringify(payload)
    }).then(r => r.json());

    state.user.name = updated.name;
    state.user.email = updated.email;
    localStorage.setItem('needwise_user', JSON.stringify(state.user));

    document.getElementById('editProfilePassword').value = '';
    checkAuthStatus();
    showToast('Profile & budget settings updated successfully!', 'success');
  } catch (err) {
    showToast(err.detail || 'Failed to update profile.', 'error');
  }
});


// --- Data Fetching & Sync ---
async function fetchDashboard() {
  try {
    const summary = await api.get('/dashboard/summary');
    state.summary = summary;
    renderAll();
  } catch (err) {
    console.error('Failed to load dashboard:', err);
  }
}

function renderAll() {
  if (!state.summary) return;

  renderKPIs(state.summary);
  renderAlerts(state.summary.alerts);
  renderWallets(state.summary.wallets);
  renderSpendDropdowns(state.summary.wallets);
  renderLedger(state.summary.recent_expenses);
  renderVaults(state.summary);
  renderDisciplineScore(state.summary);
  updateCharts(state.summary.wallets);
}

// --- Render KPI Strip ---
function renderKPIs(summary) {
  document.getElementById('kpiIncome').textContent = formatCurrency(summary.total_income);
  document.getElementById('kpiSpent').textContent = formatCurrency(summary.total_spent);
  document.getElementById('kpiRemaining').textContent = formatCurrency(summary.total_remaining);
  document.getElementById('kpiSavings').textContent = formatCurrency(summary.total_locked_savings);
  document.getElementById('kpiHealthScore').textContent = `${summary.health_score}/100`;

  // Update alert badge counter in topbar
  const alertBadge = document.getElementById('alertCountBadge');
  if (alertBadge) {
    const count = summary.alerts ? summary.alerts.length : 0;
    alertBadge.textContent = count;
    alertBadge.style.display = count > 0 ? 'inline-block' : 'none';
  }
}

// --- Render Alerts ---
function renderAlerts(alerts) {
  const container = document.getElementById('dashboardAlerts');
  if (!container) return;
  container.innerHTML = '';

  if (!alerts || alerts.length === 0) return;

  alerts.forEach(alert => {
    const banner = document.createElement('div');
    banner.className = `alert-banner alert-${alert.type}`;
    const icon = alert.type === 'critical' ? '🛑' : '⚠️';
    banner.innerHTML = `
      <div style="display:flex; align-items:center; gap:8px;">
        <span>${icon}</span>
        <span><strong>${alert.wallet_name}:</strong> ${alert.message}</span>
      </div>
      <button class="btn btn-sm btn-secondary" onclick="openSpendForWallet(${alert.wallet_id})">Refill / Spend</button>
    `;
    container.appendChild(banner);
  });
}

// --- Render Wallets (Used in Dashboard & Wallets Hub) ---
function renderWallets(wallets) {
  const dashGrid = document.getElementById('dashWalletsGrid');
  const hubGrid = document.getElementById('hubWalletsGrid');
  const countEl = document.getElementById('hubWalletCount');

  if (countEl) countEl.textContent = `${wallets.length} Active Wallets`;

  const html = wallets.length === 0 
    ? `<div style="grid-column: 1 / -1; text-align: center; padding: 40px; background: rgba(255,255,255,0.02); border-radius: var(--radius-lg); border: 1px dashed var(--card-border);">
         <p style="color: var(--text-muted); margin-bottom: 14px;">No purpose wallets created yet.</p>
         <button class="btn btn-primary" onclick="openNewWalletModal()">+ Create Purpose Wallet</button>
       </div>`
    : wallets.map(w => {
        let fillClass = 'fill-safe';
        if (w.remaining_percentage <= 20) fillClass = 'fill-danger';
        else if (w.remaining_percentage <= 40) fillClass = 'fill-caution';

        const iconSymbol = ICON_MAP[w.icon] || '💼';

        return `
          <div class="wallet-card" id="wallet-card-${w.id}">
            <div class="wallet-top">
              <div class="wallet-identity">
                <div class="wallet-icon-badge" style="background: ${w.color};">
                  ${iconSymbol}
                </div>
                <div>
                  <div class="wallet-title">${w.name}</div>
                  <div class="wallet-budget-sub">Budget: ${formatCurrency(w.allocated_amount)}</div>
                </div>
              </div>
              <div class="wallet-lock-badge ${w.is_locked ? 'locked' : 'unlocked'}" onclick="toggleWalletLock(${w.id}, ${w.is_locked})">
                ${w.is_locked ? '🔒 Locked' : '🔓 Active'}
              </div>
            </div>

            <div style="margin: 10px 0;">
              <div class="wallet-balance-num" style="color: ${w.balance <= 0 ? 'var(--rose-400)' : 'var(--text-main)'};">
                ${formatCurrency(w.balance)}
              </div>
              <div style="font-size: 11.5px; color: var(--text-muted);">Remaining Safe-to-Spend</div>
            </div>

            <div class="progress-container">
              <div class="progress-bar-fill ${fillClass}" style="width: ${Math.min(100, Math.max(0, w.remaining_percentage))}%;"></div>
            </div>

            <div class="wallet-footer-info">
              <span>Spent: ${formatCurrency(w.spent_amount)}</span>
              <span>${w.remaining_percentage}% left</span>
            </div>

            <div class="wallet-actions">
              <button class="btn btn-sm btn-secondary" style="flex: 1;" onclick="openSpendForWallet(${w.id})" ${w.is_locked ? 'disabled title="Unlock to spend"' : ''}>
                💸 Spend
              </button>
              <button class="btn btn-sm btn-icon" onclick="deleteWallet(${w.id})" title="Delete Wallet">
                🗑️
              </button>
            </div>
          </div>
        `;
      }).join('');

  if (dashGrid) dashGrid.innerHTML = html;
  if (hubGrid) hubGrid.innerHTML = html;
}

// --- Spend Form Dropdowns ---
function renderSpendDropdowns(wallets) {
  const selects = [
    document.getElementById('terminalWalletSelect'),
    document.getElementById('quickSpendWalletSelect')
  ];

  selects.forEach(sel => {
    if (!sel) return;
    const cur = sel.value;
    sel.innerHTML = '<option value="" disabled selected>Select a purpose wallet...</option>';
    wallets.forEach(w => {
      const opt = document.createElement('option');
      opt.value = w.id;
      opt.textContent = `${ICON_MAP[w.icon] || '💼'} ${w.name} (${formatCurrency(w.balance)})${w.is_locked ? ' 🔒' : ''}`;
      sel.appendChild(opt);
    });
    if (cur) sel.value = cur;
  });
}

// --- Render Transaction Ledger ---
function renderLedger(expenses) {
  const tbody = document.getElementById('ledgerTableBody');
  if (!tbody) return;

  if (!expenses || expenses.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--text-muted); padding: 32px;">No recorded transactions yet.</td></tr>`;
    return;
  }

  tbody.innerHTML = expenses.map(e => {
    const formattedDate = new Date(e.date).toLocaleDateString('en-IN', {
      month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
    });

    return `
      <tr>
        <td style="color: var(--text-muted); font-size: 12.5px;">${formattedDate}</td>
        <td>
          <div style="display:flex; align-items:center; gap:8px;">
            <div style="width:10px; height:10px; border-radius:50%; background:${e.wallet_color};"></div>
            <strong>${e.wallet_name}</strong>
          </div>
        </td>
        <td>${e.description}</td>
        <td style="color: var(--text-muted);">${e.merchant || '—'}</td>
        <td><span class="security-badge" style="font-size: 11px;">${e.payment_method}</span></td>
        <td style="color: var(--rose-400); font-weight: 700;">-${formatCurrency(e.amount)}</td>
        <td style="text-align: right;">
          <button class="btn btn-icon btn-sm" onclick="refundExpense(${e.id})" title="Refund & Delete">↩️</button>
        </td>
      </tr>
    `;
  }).join('');
}

// --- Render Vaults Section ---
function renderVaults(summary) {
  const container = document.getElementById('vaultsList');
  if (!container) return;

  const lockedWallets = summary.wallets.filter(w => w.is_locked);
  document.getElementById('vaultTotalSavings').textContent = formatCurrency(summary.total_locked_savings);
  document.getElementById('vaultSavingsRate').textContent = `${summary.savings_rate_percent}%`;

  if (lockedWallets.length === 0) {
    container.innerHTML = `<p style="color: var(--text-muted); font-size: 13px; text-align: center; padding: 24px;">No locked savings vaults yet. Lock a wallet to protect it!</p>`;
    return;
  }

  container.innerHTML = lockedWallets.map(w => `
    <div style="display: flex; justify-content: space-between; align-items: center; padding: 14px 18px; background: rgba(15,23,42,0.6); border: 1px solid var(--card-border); border-radius: var(--radius-md); margin-bottom: 10px;">
      <div style="display:flex; align-items:center; gap:12px;">
        <span style="font-size:24px;">🔒</span>
        <div>
          <div style="font-weight:700; color:var(--text-main);">${w.name}</div>
          <div style="font-size:12px; color:var(--text-muted);">${w.lock_reason || 'Protected savings vault'}</div>
        </div>
      </div>
      <div style="text-align: right; display:flex; align-items:center; gap:16px;">
        <div style="font-size:18px; font-weight:800; color:#FDE047;">${formatCurrency(w.balance)}</div>
        <button class="btn btn-sm btn-secondary" onclick="toggleWalletLock(${w.id}, true)">Unlock Vault</button>
      </div>
    </div>
  `).join('');
}

// --- Discipline Score Card ---
function renderDisciplineScore(summary) {
  const scoreEl = document.getElementById('disciplineScoreText');
  if (!scoreEl) return;
  scoreEl.textContent = `Discipline Rating: ${summary.health_score}/100`;
}

// --- Spend Action Handlers (WITH SHAKE REJECTION) ---
function openSpendForWallet(walletId) {
  navigateTo('spend');
  const sel = document.getElementById('terminalWalletSelect');
  if (sel) {
    sel.value = walletId;
    updateTerminalPreview(walletId);
    document.getElementById('terminalAmount').focus();
  }
}

function setTerminalAmount(val) {
  const input = document.getElementById('terminalAmount');
  const current = Number(input.value || 0);
  input.value = current + val;
}

function updateTerminalPreview(walletId) {
  const preview = document.getElementById('terminalBalancePreview');
  const wallet = state.summary.wallets.find(w => w.id == walletId);
  if (!wallet) {
    preview.innerHTML = '';
    return;
  }
  if (wallet.is_locked) {
    preview.innerHTML = `<span style="color:#FDE047;">🔒 Wallet is locked against spending.</span>`;
  } else {
    preview.innerHTML = `<span>● Available Balance: <strong>${formatCurrency(wallet.balance)}</strong></span>`;
  }
}

document.getElementById('terminalWalletSelect')?.addEventListener('change', (e) => {
  updateTerminalPreview(e.target.value);
});

// Dedicated Spend Form Submission
document.getElementById('terminalSpendForm')?.addEventListener('submit', async (e) => {
  e.preventDefault();
  const walletId = Number(document.getElementById('terminalWalletSelect').value);
  const amount = Number(document.getElementById('terminalAmount').value);
  const desc = document.getElementById('terminalDesc').value.trim();
  const merchant = document.getElementById('terminalMerchant').value.trim();
  const pay = document.getElementById('terminalPaymentMode').value;

  const denialBox = document.getElementById('terminalDenialBox');
  const terminalCard = document.getElementById('spendTerminalCard');

  denialBox.style.display = 'none';

  try {
    await api.post('/expenses', {
      wallet_id: walletId,
      amount: amount,
      description: desc,
      merchant: merchant || null,
      payment_method: pay
    });

    document.getElementById('terminalAmount').value = '';
    document.getElementById('terminalDesc').value = '';
    document.getElementById('terminalMerchant').value = '';

    showToast(`Authorized & Deducted ${formatCurrency(amount)}`, 'success');
    await fetchDashboard();
  } catch (err) {
    console.warn('Transaction Blocked:', err);
    const msg = err.detail || 'Transaction blocked by NeedWise rules.';

    denialBox.style.display = 'flex';
    document.getElementById('terminalDenialText').textContent = msg;

    terminalCard.classList.remove('shake');
    void terminalCard.offsetWidth;
    terminalCard.classList.add('shake');

    showToast(msg, 'error');
  }
});

// --- Lock & Unlock Behavioral Friction ---
function toggleWalletLock(walletId, isCurrentlyLocked) {
  if (isCurrentlyLocked) {
    state.pendingUnlockWalletId = walletId;
    const wallet = state.summary.wallets.find(w => w.id === walletId);
    document.getElementById('unlockWalletName').textContent = wallet ? wallet.name : 'this vault';
    document.getElementById('unlockReasonInput').value = '';
    document.getElementById('unlockConfirmCheck').checked = false;
    openModal('unlockModal');
  } else {
    lockWalletDirect(walletId);
  }
}

async function lockWalletDirect(walletId) {
  try {
    await api.patch(`/wallets/${walletId}/lock`, { reason: 'Intentional savings lock' });
    showToast('Vault secured & locked 🔒', 'success');
    await fetchDashboard();
  } catch (err) {
    showToast(err.detail || 'Failed to lock', 'error');
  }
}

document.getElementById('confirmUnlockBtn')?.addEventListener('click', async () => {
  const reason = document.getElementById('unlockReasonInput').value.trim();
  const confirmed = document.getElementById('unlockConfirmCheck').checked;

  if (!reason || reason.length < 3) {
    showToast('State a valid emergency reason to break savings.', 'error');
    return;
  }
  if (!confirmed) {
    showToast('Please confirm the checkmark.', 'error');
    return;
  }

  try {
    await api.patch(`/wallets/${state.pendingUnlockWalletId}/unlock`, { reason, confirm: true });
    closeModal('unlockModal');
    showToast('Vault unlocked. Please spend responsibly.', 'info');
    await fetchDashboard();
  } catch (err) {
    showToast(err.detail || 'Unlock failed.', 'error');
  }
});

// --- Refund / Delete Expense ---
async function refundExpense(expenseId) {
  if (!confirm('Refund this transaction back into its purpose wallet?')) return;
  try {
    await api.delete(`/expenses/${expenseId}`);
    showToast('Expense refunded back into wallet.', 'success');
    await fetchDashboard();
  } catch (err) {
    showToast(err.detail || 'Refund failed.', 'error');
  }
}

// --- Delete Wallet ---
async function deleteWallet(walletId) {
  if (!confirm('Delete this purpose wallet and its transactions?')) return;
  try {
    await api.delete(`/wallets/${walletId}`);
    showToast('Wallet removed.', 'info');
    await fetchDashboard();
  } catch (err) {
    showToast(err.detail || 'Delete failed.', 'error');
  }
}

// --- Modal Handlers ---
function openModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.add('active');
}

function closeModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.remove('active');
}

function openNewWalletModal() {
  document.getElementById('walletForm').reset();
  const unalloc = state.summary ? state.summary.unallocated_income : 0;
  document.getElementById('walletModalUnallocHint').textContent = `Unallocated remaining: ${formatCurrency(unalloc)}`;
  openModal('walletModal');
}

function selectWalletIcon(iconName, btn) {
  state.currentIcon = iconName;
  document.querySelectorAll('.icon-picker-btn').forEach(b => b.style.borderColor = 'var(--card-border)');
  btn.style.borderColor = 'var(--emerald-500)';
}

function selectWalletColor(colorHex, btn) {
  state.currentColor = colorHex;
  document.querySelectorAll('.color-picker-btn').forEach(b => b.style.outline = 'none');
  btn.style.outline = '2px solid #FFFFFF';
}

document.getElementById('walletForm')?.addEventListener('submit', async (e) => {
  e.preventDefault();
  const name = document.getElementById('walletNameInput').value.trim();
  const amount = Number(document.getElementById('walletAmountInput').value);
  const isLocked = document.getElementById('walletLockCheck').checked;

  try {
    await api.post('/wallets', {
      name,
      allocated_amount: amount,
      icon: state.currentIcon,
      color: state.currentColor,
      is_locked: isLocked
    });
    closeModal('walletModal');
    showToast(`Created wallet '${name}'`, 'success');
    await fetchDashboard();
  } catch (err) {
    showToast(err.detail || 'Failed to create wallet', 'error');
  }
});

// Income Modal
function openIncomeModal() {
  const inc = state.summary ? state.summary.total_income : 0;
  document.getElementById('incomeAmountInput').value = inc > 0 ? inc : '';
  openModal('incomeModal');
}

document.getElementById('incomeForm')?.addEventListener('submit', async (e) => {
  e.preventDefault();
  const amt = Number(document.getElementById('incomeAmountInput').value);
  try {
    await api.post('/income', { amount: amt });
    closeModal('incomeModal');
    showToast(`Monthly income updated to ${formatCurrency(amt)}`, 'success');
    await fetchDashboard();
  } catch (err) {
    showToast(err.detail || 'Failed to update income', 'error');
  }
});

// Rollover Modal
function openRolloverModal() {
  openModal('rolloverModal');
}

document.getElementById('confirmRolloverBtn')?.addEventListener('click', async () => {
  try {
    const res = await api.post('/rollover', {});
    closeModal('rolloverModal');
    showToast(res.message, 'success');
    await fetchDashboard();
  } catch (err) {
    showToast(err.detail || 'Rollover failed', 'error');
  }
});

// Demo Seeder
async function loadDemoProfile() {
  try {
    await api.post('/demo/seed', {});
    showToast('⚡ Demo profile loaded with 5 wallets & expenses!', 'success');
    await fetchDashboard();
  } catch (err) {
    showToast('Failed to load demo profile', 'error');
  }
}

function exportCSV() {
  window.location.href = `${API_BASE}/export/csv`;
}

// Initial Boot
window.addEventListener('DOMContentLoaded', () => {
  initCharts();
  checkAuthStatus();
});
