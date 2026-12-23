const API_BASE = "/api";

const page = document.body.dataset.page || "login";

let currentMode = page === "register" ? "register" : "login";

const authForm = document.getElementById("auth-form");
const submitButton = document.getElementById("submit-btn");
const messageElement = document.getElementById("message");

function showMessage(message, type = "") {
    if (!messageElement) return;

    messageElement.textContent = message;
    messageElement.className = `message ${type}`;
}

function updateMode(mode) {
    currentMode = mode;

    const isRegister = mode === "register";

    const title = document.getElementById("form-title");
    const subtitle = document.getElementById("form-subtitle");
    const nameGroup = document.getElementById("name-group");
    const nameInput = document.getElementById("full_name");
    const loginTab = document.getElementById("login-tab");
    const registerTab = document.getElementById("register-tab");

    if (title) {
        title.textContent = isRegister
            ? "Create Your Account"
            : "Welcome Back";
    }

    if (subtitle) {
        subtitle.textContent = isRegister
            ? "Register to start protecting your digital finances."
            : "Login to access your security dashboard.";
    }

    if (nameGroup) {
        nameGroup.classList.toggle("hidden", !isRegister);
    }

    if (nameInput) {
        nameInput.required = isRegister;
    }

    if (loginTab) {
        loginTab.classList.toggle("active", !isRegister);
    }

    if (registerTab) {
        registerTab.classList.toggle("active", isRegister);
    }

    if (submitButton) {
        submitButton.textContent = isRegister
            ? "Create Account →"
            : "Login Securely →";
    }

    showMessage("");
}

// Preserve support for the older tab-based authentication page.
const loginTab = document.getElementById("login-tab");
const registerTab = document.getElementById("register-tab");

if (loginTab && registerTab) {
    loginTab.addEventListener("click", () => updateMode("login"));
    registerTab.addEventListener("click", () => updateMode("register"));
    updateMode("login");
}

// Show registration success after redirecting to the login page.
const params = new URLSearchParams(window.location.search);

if (page === "login" && params.get("registered") === "1") {
    showMessage(
        "Account created successfully! Please login.",
        "success"
    );
}

if (authForm) {
    authForm.addEventListener("submit", async function(event) {
        event.preventDefault();

        if (!submitButton) return;

        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;

        const payload = {
            email: email,
            password: password
        };

        const isRegister = currentMode === "register";

        let endpoint = "/auth/login";

        if (isRegister) {
            const fullNameInput = document.getElementById("full_name");

            if (!fullNameInput) {
                showMessage("Full name field is missing.", "error");
                return;
            }

            payload.full_name = fullNameInput.value.trim();
            endpoint = "/auth/register";

            if (!payload.full_name) {
                showMessage("Please enter your full name.", "error");
                return;
            }
        }

        submitButton.disabled = true;
        submitButton.textContent = "Please wait...";

        try {
            const response = await fetch(API_BASE + endpoint, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(payload)
            });

            const data = await response.json();

            if (!response.ok) {
                const detail = data.detail;

                throw new Error(
                    typeof detail === "string"
                        ? detail
                        : "Authentication failed. Please check your details."
                );
            }

            if (isRegister) {
                authForm.reset();

                window.location.href =
                    "/frontend/index.html?registered=1";

                return;
            }

            if (!data.access_token) {
                throw new Error("Login response did not contain an access token.");
            }

            sessionStorage.setItem("ft02_token", data.access_token);

            showMessage(
                "Login successful! Opening dashboard...",
                "success"
            );

            window.location.href = "/frontend/dashboard.html";

        } catch (error) {
            showMessage(
                error.message || "Something went wrong. Please try again.",
                "error"
            );

        } finally {
            submitButton.disabled = false;

            submitButton.textContent =
                currentMode === "register"
                    ? "Create Account →"
                    : "Login Securely →";
        }
    });
}
