const state = {
  user: JSON.parse(localStorage.getItem("campusmart_user") || "null"),
};

function showMessage(id, text, isError) {
  const el = document.getElementById(id);
  el.textContent = text;
  el.className = isError ? "message error" : "message";
}

function setLoggedInView() {
  const loggedIn = Boolean(state.user);
  document.getElementById("authSection").classList.toggle("hidden", loggedIn);
  document.getElementById("shopSection").classList.toggle("hidden", !loggedIn);
  document.getElementById("userBox").classList.toggle("hidden", !loggedIn);
  if (loggedIn) {
    document.getElementById("welcomeText").textContent = "Welcome, " + state.user.full_name;
    loadProducts();
    loadOrders();
  }
}

async function loadProducts() {
  const response = await fetch("/api/products");
  const data = await response.json();
  const list = document.getElementById("productList");
  const select = document.getElementById("productSelect");
  list.innerHTML = "";
  select.innerHTML = "";
  (data.products || []).forEach((product) => {
    const card = document.createElement("div");
    card.className = "product";
    card.innerHTML = `<strong>${product.name}</strong><p>${product.description}</p><p>Price: Rs ${product.price}</p><p>Stock: ${product.stock}</p>`;
    list.appendChild(card);

    const option = document.createElement("option");
    option.value = product.id;
    option.textContent = `${product.name} (Rs ${product.price})`;
    select.appendChild(option);
  });
}

async function loadOrders() {
  if (!state.user) return;
  const response = await fetch("/api/orders?user_id=" + state.user.id);
  const data = await response.json();
  const list = document.getElementById("orderList");
  list.innerHTML = "";
  (data.orders || []).forEach((order) => {
    const item = document.createElement("li");
    item.textContent = `Order #${order.id} - Rs ${order.total} - ${order.status}`;
    list.appendChild(item);
  });
}

document.getElementById("loginForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const username = document.getElementById("loginUsername").value;
  const password = document.getElementById("loginPassword").value;
  const response = await fetch("/api/users/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const data = await response.json();
  if (!response.ok) {
    showMessage("loginMessage", data.error || "Login failed", true);
    return;
  }
  state.user = data;
  localStorage.setItem("campusmart_user", JSON.stringify(data));
  showMessage("loginMessage", "Login successful", false);
  setLoggedInView();
});

document.getElementById("registerForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const full_name = document.getElementById("registerName").value;
  const username = document.getElementById("registerUsername").value;
  const password = document.getElementById("registerPassword").value;
  const response = await fetch("/api/users/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ full_name, username, password }),
  });
  const data = await response.json();
  if (!response.ok) {
    showMessage("registerMessage", data.error || "Register failed", true);
    return;
  }
  showMessage("registerMessage", "Account created. You can login now.", false);
});

document.getElementById("orderBtn").addEventListener("click", async () => {
  const product_id = Number(document.getElementById("productSelect").value);
  const quantity = Number(document.getElementById("quantityInput").value);
  const response = await fetch("/api/orders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      user_id: state.user.id,
      items: [{ product_id, quantity }],
    }),
  });
  const data = await response.json();
  if (!response.ok) {
    showMessage("orderMessage", data.error || "Order failed", true);
    return;
  }
  showMessage("orderMessage", "Order placed. Order #" + data.id, false);
  loadProducts();
  loadOrders();
});

document.getElementById("logoutBtn").addEventListener("click", () => {
  state.user = null;
  localStorage.removeItem("campusmart_user");
  setLoggedInView();
});

setLoggedInView();
