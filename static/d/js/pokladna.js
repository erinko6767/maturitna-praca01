/**
 * REŠTAURÁCIA U ERIKA – Logika pokladne a objednávok (pokladna.js)
 * Komunikuje s FastAPI backendom, spravuje košík stola, ukladanie do SQLite,
 * uzatváranie účtu a úhradu s vygenerovaním bločka.
 */

document.addEventListener("DOMContentLoaded", () => {
    const posApp = document.getElementById("posApp");
    if (!posApp) return;

    const tableChips = document.querySelectorAll(".pos-table-chip");
    const productTiles = document.querySelectorAll(".pos-product-tile");
    const categoryPills = document.querySelectorAll("#posCategoryPills .pill");
    const searchInput = document.getElementById("posSearchInput");

    const ticketTableTitle = document.getElementById("ticketTableTitle");
    const ticketOrderMeta = document.getElementById("ticketOrderMeta");
    const ticketStatusBadge = document.getElementById("ticketStatusBadge");
    const ticketItemsList = document.getElementById("ticketItemsList");
    const ticketItemCount = document.getElementById("ticketItemCount");
    const ticketSubtotalNet = document.getElementById("ticketSubtotalNet");
    const ticketTotal = document.getElementById("ticketTotal");
    const orderNoteInput = document.getElementById("orderNoteInput");

    const saveOrderBtn = document.getElementById("saveOrderBtn");
    const closeAccountBtn = document.getElementById("closeAccountBtn");
    const openPayModalBtn = document.getElementById("openPayModalBtn");
    const cancelOrderBtn = document.getElementById("cancelOrderBtn");

    const paymentModal = document.getElementById("paymentModal");
    const closePayModalBtn = document.getElementById("closePayModalBtn");
    const cancelPayModalBtn = document.getElementById("cancelPayModalBtn");
    const confirmPayBtn = document.getElementById("confirmPayBtn");
    const payOrderNumber = document.getElementById("payOrderNumber");
    const payModalTotal = document.getElementById("payModalTotal");

    let currentTableId = parseInt(posApp.dataset.initialTable || "0", 10);
    let currentOrderId = null;
    let currentOrderNumber = null;
    let currentStatus = "volny";
    let cart = [];
    let activeCategory = "all";
    let hasUnsavedChanges = false;

    const preloadItemId = parseInt(posApp.dataset.preloadItem || "0", 10);
    const preloadQty = parseInt(posApp.dataset.preloadQty || "1", 10);
    let preloadApplied = false;

    function formatEur(val) {
        return `${Number(val).toFixed(2)} €`;
    }

    function updateStatusBadge(status) {
        currentStatus = status;
        ticketStatusBadge.className = "badge";
        if (status === "volny") {
            ticketStatusBadge.classList.add("badge-success");
            ticketStatusBadge.textContent = "Voľný stôl";
        } else if (status === "caka_na_platbu") {
            ticketStatusBadge.classList.add("badge-warning");
            ticketStatusBadge.textContent = "Čaká na zaplatenie";
        } else {
            ticketStatusBadge.classList.add("badge-danger");
            ticketStatusBadge.textContent = "Obsadený";
        }

        // Aktualizácia farby tlačidla zvoleného stola
        tableChips.forEach((chip) => {
            if (parseInt(chip.dataset.tableId, 10) === currentTableId) {
                chip.classList.remove("status-volny", "status-obsadeny", "status-caka_na_platbu");
                chip.classList.add(`status-${status}`);
            }
        });
    }

    function renderTicket() {
        if (cart.length === 0) {
            ticketItemsList.innerHTML =
                '<div class="ticket-empty">Kliknite na jedlo alebo nápoj vľavo a pridajte ho do objednávky.</div>';
        } else {
            ticketItemsList.innerHTML = cart
                .map(
                    (item, idx) => `
                <div class="ticket-line">
                    <div class="ticket-line-info">
                        <strong>${item.name}</strong>
                        <small>${formatEur(item.unit_price)} × ${item.quantity} = <strong>${formatEur(item.unit_price * item.quantity)}</strong></small>
                    </div>
                    <div class="ticket-line-controls">
                        <button type="button" class="ticket-qty-btn" data-action="dec" data-idx="${idx}">−</button>
                        <strong>${item.quantity}</strong>
                        <button type="button" class="ticket-qty-btn" data-action="inc" data-idx="${idx}">+</button>
                        <button type="button" class="ticket-remove-btn" data-action="remove" data-idx="${idx}" title="Odstrániť">&times;</button>
                    </div>
                </div>`
                )
                .join("");
        }

        const totalQty = cart.reduce((acc, i) => acc + i.quantity, 0);
        const total = cart.reduce((acc, i) => acc + i.unit_price * i.quantity, 0);
        const net = total / 1.2;

        ticketItemCount.textContent = `${totalQty} ks`;
        ticketSubtotalNet.textContent = formatEur(net);
        ticketTotal.textContent = formatEur(total);

        saveOrderBtn.disabled = cart.length === 0 || !currentTableId;
        closeAccountBtn.disabled = !currentOrderId || currentStatus === "caka_na_platbu";
        openPayModalBtn.disabled = !currentOrderId || cart.length === 0;
        cancelOrderBtn.classList.toggle("hidden", !currentOrderId);
    }

    function addProductToCart(menuItemId, name, price, qty = 1) {
        const existing = cart.find((i) => i.menu_item_id === menuItemId);
        if (existing) {
            existing.quantity = Math.min(99, existing.quantity + qty);
        } else {
            cart.push({
                menu_item_id: menuItemId,
                name,
                unit_price: price,
                quantity: qty,
            });
        }
        hasUnsavedChanges = true;
        renderTicket();
    }

    async function loadTableOrder(tableId) {
        currentTableId = tableId;
        tableChips.forEach((chip) => {
            chip.classList.toggle("active", parseInt(chip.dataset.tableId, 10) === tableId);
        });

        try {
            const res = await fetch(`/api/objednavky/stol/${tableId}`);
            const data = await res.json();
            if (!res.ok) {
                showToast(data.detail || "Nepodarilo sa načítať stôl.", "error");
                return;
            }

            ticketTableTitle.textContent = `${data.table.name} (${data.table.capacity} os.)`;
            updateStatusBadge(data.table.status);

            if (data.order) {
                currentOrderId = data.order.id;
                currentOrderNumber = data.order.order_number;
                ticketOrderMeta.textContent = `Objednávka ${data.order.order_number} • ${data.order.created_at}`;
                orderNoteInput.value = data.order.note || "";
                cart = data.order.items.map((i) => ({
                    menu_item_id: i.menu_item_id,
                    name: i.name,
                    unit_price: i.unit_price,
                    quantity: i.quantity,
                }));
            } else {
                currentOrderId = null;
                currentOrderNumber = null;
                ticketOrderMeta.textContent = "Nová objednávka (zatiaľ neuložená)";
                orderNoteInput.value = "";
                cart = [];
            }

            hasUnsavedChanges = false;

            // Ak používateľ prišiel z Jedálneho lístka cez "Pridať do objednávky"
            if (!preloadApplied && preloadItemId > 0) {
                preloadApplied = true;
                const tile = document.querySelector(`.pos-product-tile[data-id="${preloadItemId}"]`);
                if (tile) {
                    addProductToCart(
                        preloadItemId,
                        tile.dataset.name,
                        parseFloat(tile.dataset.price),
                        preloadQty
                    );
                    showToast(`Položka „${tile.dataset.name}“ (${preloadQty} ks) pridaná. Kliknite na Uložiť objednávku.`, "info");
                }
            }

            renderTicket();
        } catch (_err) {
            showToast("Chyba pri načítaní objednávky stola.", "error");
        }
    }

    async function saveOrderToServer(silent = false) {
        if (!currentTableId || cart.length === 0) {
            showToast("Pridajte aspoň jednu položku do objednávky.", "error");
            return false;
        }

        const payload = {
            table_id: currentTableId,
            note: orderNoteInput.value.trim(),
            items: cart.map((i) => ({
                menu_item_id: i.menu_item_id,
                quantity: i.quantity,
            })),
        };

        try {
            const res = await fetch("/api/objednavky/ulozit", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
            const data = await res.json();
            if (!res.ok) {
                showToast(data.detail || "Chyba pri ukladaní objednávky.", "error");
                return false;
            }

            currentOrderId = data.order.id;
            currentOrderNumber = data.order.order_number;
            ticketOrderMeta.textContent = `Objednávka ${data.order.order_number} • ${data.order.created_at}`;
            updateStatusBadge(data.table_status);
            hasUnsavedChanges = false;
            renderTicket();
            if (!silent) showToast(data.message, "success");
            return true;
        } catch (_err) {
            showToast("Nepodarilo sa uložiť objednávku.", "error");
            return false;
        }
    }

    // Eventy: výber stola
    tableChips.forEach((chip) => {
        chip.addEventListener("click", () => {
            loadTableOrder(parseInt(chip.dataset.tableId, 10));
        });
    });

    // Eventy: pridanie jedla z mriežky
    productTiles.forEach((tile) => {
        tile.addEventListener("click", () => {
            addProductToCart(
                parseInt(tile.dataset.id, 10),
                tile.dataset.name,
                parseFloat(tile.dataset.price),
                1
            );
        });
    });

    // Eventy: úprava množstva a mazanie položiek v účte
    ticketItemsList.addEventListener("click", (e) => {
        const btn = e.target.closest("button[data-action]");
        if (!btn) return;
        const idx = parseInt(btn.dataset.idx, 10);
        const action = btn.dataset.action;

        if (action === "inc") {
            cart[idx].quantity = Math.min(99, cart[idx].quantity + 1);
        } else if (action === "dec") {
            if (cart[idx].quantity > 1) {
                cart[idx].quantity -= 1;
            } else {
                cart.splice(idx, 1);
            }
        } else if (action === "remove") {
            cart.splice(idx, 1);
        }
        hasUnsavedChanges = true;
        renderTicket();
    });

    // Filtrovanie menu v pokladni
    function filterPosProducts() {
        const q = (searchInput?.value || "").trim().toLowerCase();
        productTiles.forEach((tile) => {
            const okCat = activeCategory === "all" || tile.dataset.category === activeCategory;
            const okSearch = !q || tile.dataset.search.includes(q);
            tile.classList.toggle("hidden", !(okCat && okSearch));
        });
    }

    categoryPills.forEach((pill) => {
        pill.addEventListener("click", () => {
            categoryPills.forEach((p) => p.classList.remove("active"));
            pill.classList.add("active");
            activeCategory = pill.dataset.category;
            filterPosProducts();
        });
    });

    searchInput?.addEventListener("input", filterPosProducts);

    // Uloženie objednávky
    saveOrderBtn.addEventListener("click", () => saveOrderToServer(false));

    // Uzavretie účtu (stôl oranžový – čaká na zaplatenie)
    closeAccountBtn.addEventListener("click", async () => {
        if (hasUnsavedChanges) {
            const saved = await saveOrderToServer(true);
            if (!saved) return;
        }
        try {
            const res = await fetch(`/api/objednavky/${currentOrderId}/uzavriet`, {
                method: "POST",
            });
            const data = await res.json();
            if (!res.ok) {
                showToast(data.detail || "Účet sa nepodarilo uzavrieť.", "error");
                return;
            }
            updateStatusBadge(data.table_status);
            renderTicket();
            showToast(data.message, "success");
        } catch (_err) {
            showToast("Chyba pri uzatváraní účtu.", "error");
        }
    });

    // Otvorenie modalu platby
    openPayModalBtn.addEventListener("click", async () => {
        if (hasUnsavedChanges) {
            const saved = await saveOrderToServer(true);
            if (!saved) return;
        }
        const total = cart.reduce((acc, i) => acc + i.unit_price * i.quantity, 0);
        payOrderNumber.textContent = currentOrderNumber || "";
        payModalTotal.textContent = formatEur(total);
        paymentModal.classList.remove("hidden");
    });

    const closePayModal = () => paymentModal.classList.add("hidden");
    closePayModalBtn.addEventListener("click", closePayModal);
    cancelPayModalBtn.addEventListener("click", closePayModal);

    // Potvrdenie platby -> uvoľnenie stola + presmerovanie na bloček
    confirmPayBtn.addEventListener("click", async () => {
        const selectedMethod =
            document.querySelector('input[name="paymentMethod"]:checked')?.value || "Hotovosť";
        try {
            const res = await fetch(`/api/objednavky/${currentOrderId}/zaplatit`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ payment_method: selectedMethod }),
            });
            const data = await res.json();
            if (!res.ok) {
                showToast(data.detail || "Platbu sa nepodarilo dokončiť.", "error");
                return;
            }
            showToast(data.message, "success");
            setTimeout(() => {
                window.location.href = data.receipt_url;
            }, 450);
        } catch (_err) {
            showToast("Chyba pri spracovaní platby.", "error");
        }
    });

    // Storno nezaplatenej objednávky
    cancelOrderBtn.addEventListener("click", async () => {
        const confirmed = await showConfirmModal(
            "Stornovať objednávku",
            `Naozaj chcete stornovať objednávku ${currentOrderNumber} a uvoľniť stôl?`
        );
        if (!confirmed) return;

        try {
            const res = await fetch(`/api/objednavky/${currentOrderId}`, {
                method: "DELETE",
            });
            const data = await res.json();
            if (!res.ok) {
                showToast(data.detail || "Objednávku sa nepodarilo stornovať.", "error");
                return;
            }
            showToast(data.message, "success");
            await loadTableOrder(currentTableId);
        } catch (_err) {
            showToast("Chyba komunikácie so serverom.", "error");
        }
    });

    // Úvodné načítanie zvoleného stola
    if (currentTableId > 0) {
        loadTableOrder(currentTableId);
    }
});
