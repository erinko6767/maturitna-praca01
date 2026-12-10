/**
 * REŠTAURÁCIA U ERIKA – Interaktivita dashboardu (dashboard.js)
 * Zvýrazňuje živé karty a pripravuje plynulé načítanie prehľadu.
 */

document.addEventListener("DOMContentLoaded", () => {
    const kpiCards = document.querySelectorAll(".kpi-card");
    kpiCards.forEach((card, index) => {
        card.style.opacity = "0";
        card.style.transform = "translateY(8px)";
        setTimeout(() => {
            card.style.transition = "opacity 0.25s ease, transform 0.25s ease";
            card.style.opacity = "1";
            card.style.transform = "translateY(0)";
        }, 60 * index);
    });
});