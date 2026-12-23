(() => {
    "use strict";

    const API_BASE = "/api";
    const token = sessionStorage.getItem("ft02_token");

    const button = document.getElementById("generate-unified-risk");
    const countElement = document.getElementById("unified-scan-count");
    const errorElement = document.getElementById("unified-risk-error");
    const resultElement = document.getElementById("unified-risk-result");

    const scoreElement = document.getElementById("unified-risk-score");
    const levelElement = document.getElementById("unified-risk-level");
    const recommendationElement =
        document.getElementById("unified-risk-recommendation");

    const modulesElement = document.getElementById("unified-modules");
    const moduleScoresElement =
        document.getElementById("unified-module-scores");
    const indicatorsElement =
        document.getElementById("unified-indicators");

    const savedIdElement = document.getElementById("unified-saved-id");

    if (!token) {
        window.location.replace("/frontend/index.html");
        return;
    }

    const MODULE_NAMES = {
        text_result: "Message Analysis",
        url_result: "URL Analysis",
        qr_result: "QR Analysis",
        social_result: "Social Engineering Analysis",
        transaction_result: "Transaction Analysis"
    };

    function getPayload() {
        return window.FT02ScanResults.getPayload();
    }

    function updateAvailableScans() {
        const payload = getPayload();
        const entries = Object.entries(payload);

        countElement.textContent = entries.length
            ? `${entries.length} completed scan module(s) available.`
            : "No completed scans available. Complete at least one scan first.";

        button.disabled = entries.length === 0;
    }

    function showError(message) {
        errorElement.textContent = message;
        errorElement.classList.remove("hidden");
    }

    function clearError() {
        errorElement.textContent = "";
        errorElement.classList.add("hidden");
    }

    function appendListItem(list, text) {
        const item = document.createElement("li");
        item.textContent = String(text);
        list.appendChild(item);
    }

    function renderResult(data, submittedPayload) {
        if (
            !data ||
            typeof data !== "object" ||
            !Number.isFinite(Number(data.risk_score)) ||
            Number(data.risk_score) < 0 ||
            Number(data.risk_score) > 100
        ) {
            throw new Error("Invalid unified risk result received.");
        }

        scoreElement.textContent = Number(data.risk_score);
        levelElement.textContent = data.risk_level || "Unknown";

        recommendationElement.textContent =
            data.recommendation || "Verify suspicious requests independently.";

        modulesElement.replaceChildren();
        moduleScoresElement.replaceChildren();
        indicatorsElement.replaceChildren();

        (data.modules_analyzed || []).forEach(module => {
            appendListItem(
                modulesElement,
                MODULE_NAMES[`${module}_result`] || module
            );
        });

        Object.entries(submittedPayload).forEach(([key, result]) => {
            appendListItem(
                moduleScoresElement,
                `${MODULE_NAMES[key]}: ${result.risk_score}/100`
            );
        });

        const indicators = Array.isArray(data.indicators)
            ? data.indicators
            : [];

        if (indicators.length === 0) {
            appendListItem(
                indicatorsElement,
                "No specific risk indicators were returned."
            );
        } else {
            indicators.forEach(indicator => {
                const source = indicator.source || "Unknown module";
                const description = indicator.description || "Unspecified indicator";

                appendListItem(
                    indicatorsElement,
                    `${source}: ${description}`
                );
            });
        }

        savedIdElement.textContent = data.saved_scan_id
            ? `Assessment saved successfully. Scan ID: ${data.saved_scan_id}`
            : "";

        resultElement.classList.remove("hidden");
    }

    async function generateAssessment() {
        clearError();
        resultElement.classList.add("hidden");

        const payload = getPayload();

        if (Object.keys(payload).length === 0) {
            showError("Complete at least one scan before generating an assessment.");
            return;
        }

        button.disabled = true;
        button.textContent = "Calculating Unified Risk...";

        try {
            const response = await fetch(`${API_BASE}/risk/assess`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify(payload)
            });

            const data = await response.json().catch(() => ({}));

            if (response.status === 401 || response.status === 403) {
                sessionStorage.removeItem("ft02_token");
                window.location.replace("/frontend/index.html");
                return;
            }

            if (!response.ok) {
                throw new Error(
                    typeof data.detail === "string"
                        ? data.detail
                        : "Unified risk assessment failed."
                );
            }

            renderResult(data, payload);

        } catch (error) {
            showError(
                error.message || "Unable to generate unified risk assessment."
            );
        } finally {
            button.textContent = "Generate Unified Risk Score";
            updateAvailableScans();
        }
    }

    button.addEventListener("click", generateAssessment);

    window.addEventListener(
        "ft02:scan-results-updated",
        updateAvailableScans
    );

    updateAvailableScans();
})();