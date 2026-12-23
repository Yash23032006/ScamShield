(() => {
    "use strict";

    const API_BASE = "/api";
    const token = sessionStorage.getItem("ft02_token");

    const form = document.getElementById("url-scan-form");
    const input = document.getElementById("url-input");
    const button = document.getElementById("url-scan-btn");
    const message = document.getElementById("url-scan-message");
    const result = document.getElementById("url-result");

    const riskScore = document.getElementById("url-risk-score");
    const riskLevel = document.getElementById("url-risk-level");
    const analyzedValue = document.getElementById("url-analyzed-value");
    const indicators = document.getElementById("url-indicators");
    const recommendation = document.getElementById("url-recommendation");

    if (!token) {
        window.location.replace("/frontend/index.html");
        return;
    }

    function showMessage(text, type) {
        message.textContent = text;
        message.className = `url-scan-message ${type}`;
    }

    function clearMessage() {
        message.textContent = "";
        message.className = "url-scan-message hidden";
    }

    function displayIndicators(items) {
        indicators.replaceChildren();

        if (!Array.isArray(items) || items.length === 0) {
            const item = document.createElement("li");
            item.textContent = "No suspicious indicators reported.";
            indicators.appendChild(item);
            return;
        }

        items.forEach((indicator) => {
            const item = document.createElement("li");

            if (typeof indicator === "string") {
                item.textContent = indicator;
            } else {
                item.textContent = JSON.stringify(indicator);
            }

            indicators.appendChild(item);
        });
    }

    function displayResult(data) {
        const analysis = data?.analysis;

        if (!analysis || typeof analysis !== "object") {
            throw new Error("The server returned an unexpected analysis response.");
        }

        riskScore.textContent = analysis.risk_score ?? "—";
        riskLevel.textContent = analysis.risk_level ?? "Unknown";
        analyzedValue.textContent = analysis.url || input.value;
        recommendation.textContent =
            analysis.recommendation || "Verify the website independently before interacting with it.";

        displayIndicators(analysis.indicators);

        // Save URL analysis for unified risk assessment.
        window.FT02ScanResults.save("url", {
            risk_score: Number(analysis.risk_score),
            risk_level: analysis.risk_level,
            indicators: analysis.indicators || []
        });

        result.classList.remove("hidden");
        if (data.saved_scan_id) {
            showMessage(
                `Analysis completed successfully. Scan ID: ${data.saved_scan_id}`,
                "success"
            );
        } else {
            showMessage("Analysis completed successfully.", "success");
        }
    }

    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        clearMessage();
        result.classList.add("hidden");

        const url = input.value.trim();

        if (!url) {
            showMessage("Please enter a website URL.", "error");
            return;
        }

        button.disabled = true;
        button.textContent = "Analyzing...";

        try {
            const response = await fetch(`${API_BASE}/url/analyze`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({ url })
            });

            const data = await response.json().catch(() => ({}));

            if (response.status === 401 || response.status === 403) {
                sessionStorage.removeItem("ft02_token");
                window.location.replace("/frontend/index.html");
                return;
            }

            if (!response.ok) {
                const detail = data.detail;
                const errorText = typeof detail === "string"
                    ? detail
                    : "URL analysis failed. Please try again.";

                throw new Error(errorText);
            }

            displayResult(data);

        } catch (error) {
            showMessage(
                error.message || "Unable to connect to the server.",
                "error"
            );
        } finally {
            button.disabled = false;
            button.textContent = "Analyze URL";
        }
    });

})();
