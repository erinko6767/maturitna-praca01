/**
 * REŠTAURÁCIA U ERIKA – Interaktivita jedálneho a nápojového lístka (menu.js)
 * Zabezpečuje filtrovanie podľa kategórie, živé vyhľadávanie, pridanie položky
 * do objednávky na vybraný stôl a kompletnú správu položiek menu (CRUD).
 */

document.addEventListener("DOMContentLoaded", () => {
    const searchInput = document.getElementById("menuSearchInput");
    const categoryPills = document.querySelectorAll("#menuCategoryPills .pill");
    const cards = document.querySelectorAll(".menu-card");
    const emptyState = document.getElementById("menuEmptyState");
    const quickTableSelect = document.getElementById("quickTableSelect");

    let activeCategory = "all";

    function applyFilters() {
        const query = (searchInput?.value || "").trim().toLowerCase();
        let visibleCount = 0;

        cards.forEach((card) => {
            const cat = card.dataset.category;
            const name = card.dataset.name;
            const matchesCat = activeCategory === "all" || cat === activeCategory;
            const matchesSearch = !query || name.includes(query);

            if (matchesCat && matchesSearch) {
                card.classList.remove("hidden");
                visibleCount += 1;
            } else {
                card.classList.add("hidden");
            }
        });

        emptyState?.classList.toggle("hidden", visibleCount > 0);
    }

    categoryPills.forEach((pill) => {
        pill.addEventListener("click", () => {
            categoryPills.forEach((p) => p.classList.remove("active"));
            pill.classList.add("active");
            activeCategory = pill.dataset.category;
            applyFilters();
        });
    });

    searchInput?.addEventListener("input", applyFilters);

    // Stepper počtu kusov + tlačidlo Pridať do objednávky
    cards.forEach((card) => {
        const minusBtn = card.querySelector(".qty-minus");
        const plusBtn = card.querySelector(".qty-plus");
        const qtyInput = card.querySelector(".qty-input");
        const addBtn = card.querySelector(".add-to-order-btn");

        minusBtn?.addEventListener("click", () => {
            const val = Math.max(1, parseInt(qtyInput.value || "1", 10) - 1);
            qtyInput.value = val;
        });

        plusBtn?.addEventListener("click", () => {
            const val = Math.min(99, parseInt(qtyInput.value || "1", 10) + 1);
            qtyInput.value = val;
        });

        addBtn?.addEventListener("click", () => {
            const tableId = quickTableSelect?.value || "";
            const qty = Math.max(1, parseInt(qtyInput.value || "1", 10));
            const itemId = addBtn.dataset.itemId;
            window.location.href = `/pokladna?table_id=${encodeURIComponent(tableId)}&add_item=${encodeURIComponent(itemId)}&qty=${encodeURIComponent(qty)}`;
        });
    });

    // Správa položiek menu (Modal: Pridať / Upraviť / Odstrániť)
    const modal = document.getElementById("menuItemModal");
    const form = document.getElementById("menuItemForm");
    const modalTitle = document.getElementById("menuModalTitle");
    const openAddBtn = document.getElementById("openAddMenuModalBtn");
    const closeBtn = document.getElementById("closeMenuModalBtn");
    const cancelBtn = document.getElementById("cancelMenuModalBtn");

    const idField = document.getElementById("menuItemId");
    const nameField = document.getElementById("menuName");
    const catField = document.getElementById("menuCategory");
    const priceField = document.getElementById("menuPrice");
    const descField = document.getElementById("menuDescription");
    const imgField = document.getElementById("menuImageUrl");

    const closeModal = () => modal?.classList.add("hidden");

    openAddBtn?.addEventListener("click", () => {
        idField.value = "";
        nameField.value = "";
        catField.value = "Hlavné jedlá";
        priceField.value = "";
        descField.value = "";
        imgField.value = "";
        modalTitle.textContent = "Pridať novú položku do menu";
        modal.classList.remove("hidden");
    });

    closeBtn?.addEventListener("click", closeModal);
    cancelBtn?.addEventListener("click", closeModal);

    document.querySelectorAll(".edit-menu-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            const card = btn.closest(".menu-card");
            idField.value = card.dataset.id;
            nameField.value = card.dataset.rawName;
            catField.value = card.dataset.category;
            priceField.value = Number(card.dataset.rawPrice).toFixed(2);
            descField.value = card.dataset.rawDesc;
            imgField.value = card.dataset.rawImage;
            modalTitle.textContent = "Upraviť položku menu";
            modal.classList.remove("hidden");
        });
    });

    form?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const itemId = idField.value;
        const payload = {
            name: nameField.value.trim(),
            category: catField.value,
            price: parseFloat(priceField.value),
            description: descField.value.trim(),
            image_url: imgField.value.trim(),
            is_available: true,
        };

        if (!payload.name || Number.isNaN(payload.price) || payload.price <= 0) {
            showToast("Zadajte platný názov a cenu väčšiu ako 0 €.", "error");
            return;
        }

        const url = itemId ? `/api/menu/${itemId}` : "/api/menu";
        const method = itemId ? "PUT" : "POST";

        try {
            const res = await fetch(url, {
                method,
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
            const data = await res.json();
            if (!res.ok) {
                showToast(data.detail || "Chyba pri ukladaní položky.", "error");
                return;
            }
            showToast(data.message || "Položka bola uložená.", "success");
            setTimeout(() => window.location.reload(), 550);
        } catch (_err) {
            showToast("Nepodarilo sa spojiť so serverom.", "error");
        }
    });

    document.querySelectorAll(".delete-menu-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
            const card = btn.closest(".menu-card");
            const itemName = card.dataset.rawName;
            const confirmed = await showConfirmModal(
                "Odstrániť položku menu",
                `Naozaj chcete odstrániť „${itemName}“ z jedálneho lístka?`
            );
            if (!confirmed) return;

            try {
                const res = await fetch(`/api/menu/${card.dataset.id}`, {
                    method: "DELETE",
                });
                const data = await res.json();
                if (!res.ok) {
                    showToast(data.detail || "Položku sa nepodarilo odstrániť.", "error");
                    return;
                }
                showToast(data.message, "success");
                card.remove();
            } catch (_err) {
                showToast("Chyba komunikácie so serverom.", "error");
            }
        });
    });
});