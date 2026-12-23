(() => {
    "use strict";
    const API_BASE = "/api";
    const token = sessionStorage.getItem("ft02_token");

    // Run Social Engineering detector and save its result.
    async function saveSocialAnalysis(message) {
        try {
            const response = await fetch(`${API_BASE}/social/analyze`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({ message })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || "Social analysis failed");
            }

            const analysis = data.analysis;

            if (
                !analysis ||
                !Number.isFinite(Number(analysis.risk_score))
            ) {
                throw new Error("Invalid social analysis response");
            }

            window.FT02ScanResults.save("social", {
                risk_score: Number(analysis.risk_score),
                risk_level: analysis.risk_level,
                indicators: analysis.indicators || []
            });

            console.log("Social Engineering result saved.");

        } catch (error) {
            console.error("Social Engineering analysis:", error);
        }
    }

    const form = document.getElementById("message-scan-form");
    const input = document.getElementById("message-input");
    const button = document.getElementById("message-scan-btn");
    const status = document.getElementById("message-scan-status");
    const result = document.getElementById("message-result");
    const characterCount = document.getElementById("message-character-count");

    const riskScore = document.getElementById("message-risk-score");
    const riskLevel = document.getElementById("message-risk-level");
    const prediction = document.getElementById("message-prediction");
    const analyzedContent = document.getElementById("message-analyzed-content");
    const explanation = document.getElementById("message-explanation");
    const recommendation = document.getElementById("message-recommendation");

    // New classification result elements.
    const scamType = document.getElementById("message-scam-type");
    const confidence = document.getElementById("message-confidence");
    const indicatorsContainer = document.getElementById("message-scam-indicators");

    if (!token) {
        window.location.replace("/frontend/index.html");
        return;
    }

    function showStatus(text, type) {
        status.textContent = text;
        status.className = `url-scan-message ${type}`;
    }

    function clearStatus() {
        status.textContent = "";
        status.className = "url-scan-message hidden";
    }

    input.addEventListener("input", () => {
        characterCount.textContent =
            `${input.value.length} / 5000 characters`;
    });

    function displayIndicators(indicators) {

        if (!indicatorsContainer) return;

        indicatorsContainer.replaceChildren();

        if (!Array.isArray(indicators) || indicators.length === 0) {
            const item = document.createElement("li");
            item.textContent = "No specific category indicators identified.";
            indicatorsContainer.appendChild(item);
            return;
        }

        indicators.forEach(indicator => {

            const item = document.createElement("li");

            if (typeof indicator === "string") {
                item.textContent = indicator;
            } else if (indicator && typeof indicator === "object") {
                item.textContent =
                    indicator.description || "Suspicious indicator detected.";
            } else {
                item.textContent = "Suspicious indicator detected.";
            }

            indicatorsContainer.appendChild(item);
        });
    }

    function displayResult(data, submittedMessage) {

        const analysis = data?.analysis;

        if (!analysis || typeof analysis !== "object") {
            throw new Error("Unexpected response received from the server.");
        }

        if (
            !analysis.prediction ||
            !analysis.risk_level ||
            !analysis.message
        ) {
            throw new Error("The ML analysis response is incomplete.");
        }

        const isScam = analysis.prediction === "scam";

        // Use the backend risk result.
        const score = Number(data.risk_score);

        if (!Number.isFinite(score)) {
            throw new Error("Invalid risk score received from server.");
        }

        const displayedRiskLevel = data.risk_level;

        riskScore.textContent = score;
        riskLevel.textContent = displayedRiskLevel;

        prediction.textContent = isScam ? "Scam Detected" : "Legitimate";

        analyzedContent.textContent = submittedMessage;
        explanation.textContent = analysis.message;

        // Display scam category.
        if (scamType) {
            scamType.textContent = data.scam_type || "Not identified";
        }

        // Display model confidence.
        if (confidence) {
            confidence.textContent =
                `${Number(analysis.confidence).toFixed(2)}%`;
        }

        // Display matched classification indicators.
        displayIndicators(analysis.matched_indicators || []);

        // Use category-specific recommendation from backend.
        recommendation.textContent =
            data.recommendation ||
            "Verify unexpected requests independently.";

        // Save normalized result for unified risk assessment.
        const indicators = [
            ...(analysis.matched_indicators || []),
            ...(isScam ? [analysis.message] : [])
        ];

        window.FT02ScanResults.save("text", {
            risk_score: score,
            risk_level: displayedRiskLevel,
            scam_type: data.scam_type || "Legitimate",
            confidence: analysis.confidence,
            indicators: indicators
        });

        result.classList.remove("hidden");

        if (data.saved_scan_id) {
            showStatus(
                `Analysis completed successfully. Scan ID: ${data.saved_scan_id}`,
                "success"
            );
        } else {
            showStatus("Analysis completed successfully.", "success");
        }
    }

    form.addEventListener("submit", async (event) => {

        event.preventDefault();

        clearStatus();
        result.classList.add("hidden");

        const message = input.value.trim();

        if (!message) {
            showStatus("Please enter a message to analyze.", "error");
            return;
        }

        if (message.length > 5000) {
            showStatus("Message cannot exceed 5000 characters.", "error");
            return;
        }

        button.disabled = true;
        button.textContent = "Analyzing...";

        try {

            const response = await fetch(`${API_BASE}/scam/detect`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({ message })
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
                    : "Message analysis failed. Please try again.";

                throw new Error(errorText);
            }
            displayResult(data, message);

            // Run social analysis without blocking the text result.
            saveSocialAnalysis(message);
        } catch (error) {
            showStatus(
                error.message || "Unable to connect to the server.",
                "error"
            );
        } finally {
            button.disabled = false;
            button.textContent = "Analyze Message";
        }
    });
})();