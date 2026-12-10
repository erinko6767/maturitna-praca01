/**
 * REŠTAURÁCIA U ERIKA – Hlavný klientsky skript (main.js)
 * Zabezpečuje živé slovenské hodiny, responzívnu bočnú navigáciu,
 * toast notifikácie a vlastný potvrdzovací modal.
 */

function updateLiveClock() {
    const dateEl = document.getElementById("liveDate");
    const timeEl = document.getElementById("liveTime");
    if (!dateEl || !timeEl) return;

    const now = new Date();
    dateEl.textContent = now.toLocaleDateString("sk-SK", {
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
    });
    timeEl.textContent = now.toLocaleTimeString("sk-SK", {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
    });
}

function showToast(message, type = "info") {
    const container = document.getElementById("toastContainer");
    if (!container) return;

    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = "0";
        toast.style.transform = "translateY(8px)";
        toast.style.transition = "all 0.2s ease";
        setTimeout(() => toast.remove(), 220);
    }, 3200);
}

function showConfirmModal(title, message) {
    return new Promise((resolve) => {
        const modal = document.getElementById("confirmModal");
        const titleEl = document.getElementById("confirmModalTitle");
        const msgEl = document.getElementById("confirmModalMessage");
        const okBtn = document.getElementById("confirmModalOk");
        const cancelBtn = document.getElementById("confirmModalCancel");
        const closeBtn = document.getElementById("confirmModalClose");

        if (!modal) {
            resolve(false);
            return;
        }

        titleEl.textContent = title;
        msgEl.textContent = message;
        modal.classList.remove("hidden");

        const cleanup = (result) => {
            modal.classList.add("hidden");
            okBtn.removeEventListener("click", onOk);
            cancelBtn.removeEventListener("click", onCancel);
            closeBtn.removeEventListener("click", onCancel);
            resolve(result);
        };

        const onOk = () => cleanup(true);
        const onCancel = () => cleanup(false);

        okBtn.addEventListener("click", onOk);
        cancelBtn.addEventListener("click", onCancel);
        closeBtn.addEventListener("click", onCancel);
    });
}

document.addEventListener("DOMContentLoaded", () => {
    updateLiveClock();
    setInterval(updateLiveClock, 1000);

    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("sidebarOverlay");
    const openBtn = document.getElementById("menuToggleBtn");
    const closeBtn = document.getElementById("sidebarCloseBtn");

    const closeSidebar = () => {
        sidebar?.classList.remove("open");
        overlay?.classList.remove("active");
    };

    openBtn?.addEventListener("click", () => {
        sidebar?.classList.add("open");
        overlay?.classList.add("active");
    });

    closeBtn?.addEventListener("click", closeSidebar);
    overlay?.addEventListener("click", closeSidebar);
});