(() => {
    const token = sessionStorage.getItem("ft02_token");
    const page = document.body.dataset.page || "";

    const publicPages = ["login", "register"];

    // Protect dashboard and scanner pages.
    if (!token && !publicPages.includes(page)) {
        window.location.replace("/frontend/index.html");
        return;
    }

    // Prevent authenticated users from returning to login/register.
    if (token && publicPages.includes(page)) {
        window.location.replace("/frontend/dashboard.html");
        return;
    }

    // Shared logout functionality.
    const logoutButton = document.getElementById("logout-btn");

    if (logoutButton) {
        logoutButton.addEventListener("click", () => {
            sessionStorage.removeItem("ft02_token");
            window.location.replace("/frontend/index.html");
        });
    }
})();
