const notice = document.getElementById("notice");

function setNotice(message, ok = false) {
  notice.textContent = message || "";
  notice.classList.toggle("ok", Boolean(ok && message));
}

async function api(path, options) {
  const response = await fetch(path, options);
  const payload = await response.json();
  if (!payload.ok) {
    throw new Error(payload.message || "请求失败");
  }
  return payload.data;
}

function userSlip(user) {
  const item = document.createElement("li");
  item.innerHTML = `
    <div class="meta">${user.id} · ${user.name}</div>
    <div class="balance">${user.balance}<span class="meta"> 页</span></div>
    <form class="row-actions topup">
      <input name="pages" type="number" min="1" value="10" aria-label="充值页数">
      <button type="submit" class="ghost">充值</button>
    </form>
  `;
  item.querySelector("form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const pages = Number(event.target.pages.value);
    try {
      await api(`/api/users/${user.id}/top-up`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pages }),
      });
      setNotice(`${user.id} 已充值 ${pages} 页`, true);
      await refresh();
    } catch (error) {
      setNotice(error.message);
    }
  });
  return item;
}

function jobRow(job) {
  const item = document.createElement("li");
  const actions = job.status === "queued"
    ? `<div class="row-actions">
        <button type="button" data-print>标记已打印</button>
        <button type="button" class="ghost" data-cancel>取消并退页</button>
      </div>`
    : "";
  item.innerHTML = `
    <strong>${job.id}</strong> · ${job.user_id} · ${job.pages} 页
    <div class="meta">状态：${job.status}</div>
    ${actions}
  `;
  const printBtn = item.querySelector("[data-print]");
  const cancelBtn = item.querySelector("[data-cancel]");
  if (printBtn) {
    printBtn.addEventListener("click", async () => {
      try {
        await api(`/api/jobs/${job.id}/print`, { method: "POST" });
        setNotice(`${job.id} 已出纸`, true);
        await refresh();
      } catch (error) {
        setNotice(error.message);
      }
    });
  }
  if (cancelBtn) {
    cancelBtn.addEventListener("click", async () => {
      try {
        await api(`/api/jobs/${job.id}/cancel`, { method: "POST" });
        setNotice(`${job.id} 已取消，页数已退回`, true);
        await refresh();
      } catch (error) {
        setNotice(error.message);
      }
    });
  }
  return item;
}

async function refresh() {
  const [users, jobs] = await Promise.all([api("/api/users"), api("/api/jobs")]);
  document.getElementById("user-count").textContent = `${users.length} 人`;
  document.getElementById("job-count").textContent = `${jobs.length} 单`;
  const userList = document.getElementById("user-list");
  const jobList = document.getElementById("job-list");
  userList.replaceChildren(...users.map(userSlip));
  jobList.replaceChildren(...jobs.map(jobRow));
}

document.getElementById("create-user").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  try {
    const user = await api("/api/users", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: form.name.value,
        initial_balance: Number(form.initial_balance.value),
      }),
    });
    form.reset();
    form.initial_balance.value = 20;
    setNotice(`已开户 ${user.id}`, true);
    await refresh();
  } catch (error) {
    setNotice(error.message);
  }
});

document.getElementById("submit-job").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  try {
    const job = await api("/api/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        user_id: form.user_id.value.trim(),
        pages: Number(form.pages.value),
      }),
    });
    setNotice(`已提交 ${job.id}，扣除 ${job.pages} 页`, true);
    await refresh();
  } catch (error) {
    setNotice(error.message);
  }
});

refresh().catch((error) => setNotice(error.message));
