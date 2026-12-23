(() => {
    "use strict";

    const API_BASE = "/api";
    const token = sessionStorage.getItem("ft02_token");
    const form = document.getElementById("qr-scan-form");
    const fileInput = document.getElementById("qr-file");
    const fileName = document.getElementById("qr-file-name");
    const button = document.getElementById("qr-scan-btn");
    const status = document.getElementById("qr-scan-message");
    const result = document.getElementById("qr-result");

    const riskScore = document.getElementById("qr-risk-score");
    const riskLevel = document.getElementById("qr-risk-level");
    const contentType = document.getElementById("qr-content-type");
    const decodedContent = document.getElementById("qr-decoded-content");
    const indicators = document.getElementById("qr-indicators");
    const recommendation = document.getElementById("qr-recommendation");

    const MAX_FILE_SIZE = 5 * 1024 * 1024;
    const ALLOWED_TYPES = ["image/png", "image/jpeg"];

    if (!token) {
        window.location.replace("/frontend/index.html");
        return;
    }

    function showStatus(text, type) {
        status.textContent = text;
        status.className = `qr-scan-message ${type}`;
    }

    function clearStatus() {
        status.textContent = "";
        status.className = "qr-scan-message hidden";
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
                item.textContent = indicator.description
                    || JSON.stringify(indicator);
            }

            indicators.appendChild(item);
        });
    }

    function displayResult(data) {
        const analysis = data?.analysis;

        if (!analysis || typeof analysis !== "object") {
            throw new Error("Unexpected response received from the server.");
        }

        const score = Number(analysis.risk_score);

        if (!Number.isFinite(score) || score < 0 || score > 100) {
            throw new Error("The server returned an invalid risk score.");
        }

        riskScore.textContent = score;
        riskLevel.textContent = analysis.risk_level || "Unknown";
        contentType.textContent = analysis.content_type || "Unknown";
        decodedContent.textContent =
            analysis.decoded_content || "No decoded content available.";

        recommendation.textContent =
            analysis.recommendation || "Verify the QR content independently before taking action.";

        displayIndicators(analysis.indicators);

        // Save QR analysis for unified risk assessment.
        window.FT02ScanResults.save("qr", {
            risk_score: score,
            risk_level: analysis.risk_level,
            indicators: analysis.indicators || []
        });

        result.classList.remove("hidden");

        if (data.saved_scan_id) {
            showStatus(
                `QR analysis completed successfully. Scan ID: ${data.saved_scan_id}`,
                "success"
            );
        } else {
            showStatus("QR analysis completed successfully.", "success");
        }
    }

    fileInput.addEventListener("change", () => {
        const file = fileInput.files[0];

        result.classList.add("hidden");
        clearStatus();

        fileName.textContent = file
            ? `Selected: ${file.name}`
            : "No image selected.";
    });

    form.addEventListener("submit", async (event) => {
        event.preventDefault();

        clearStatus();
        result.classList.add("hidden");

        const file = fileInput.files[0];

        if (!file) {
            showStatus("Please select a QR code image.", "error");
            return;
        }

        if (!ALLOWED_TYPES.includes(file.type)) {
            showStatus("Only PNG and JPEG images are allowed.", "error");
            return;
        }

        if (file.size > MAX_FILE_SIZE) {
            showStatus("Image size must not exceed 5 MB.", "error");
            return;
        }

        if (file.size === 0) {
            showStatus("The selected image is empty.", "error");
            return;
        }

        button.disabled = true;
        button.textContent = "Analyzing QR Code...";

        try {
            const formData = new FormData();
            formData.append("file", file);

            const response = await fetch(`${API_BASE}/qr/analyze`, {
                method: "POST",
                headers: {
                    "Authorization": `Bearer ${token}`
                },
                body: formData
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
                    : "QR analysis failed. Please try again.";

                throw new Error(errorText);
            }

            displayResult(data);

        } catch (error) {
            showStatus(
                error.message || "Unable to connect to the server.",
                "error"
            );
        } finally {
            button.disabled = false;
            button.textContent = "Analyze QR Code";
        }
    });

})();