
(() => {
    "use strict";

    const API_BASE = "/api";
    const token = sessionStorage.getItem("ft02_token");

    const form = document.getElementById("transaction-form");
    const button = document.getElementById("transaction-submit");
    const status = document.getElementById("transaction-status");
    const result = document.getElementById("transaction-result");

    const recipientUpi = document.getElementById("recipient-upi");
    const recipientName = document.getElementById("recipient-name");
    const amount = document.getElementById("transaction-amount");
    const purpose = document.getElementById("transaction-purpose");
    const paymentMessage = document.getElementById("payment-message");

    if (!token) {
        window.location.replace("/frontend/index.html");
        return;
    }

    function showStatus(message, type) {
        status.textContent = message;
        status.className = `qr-scan-message ${type}`;
    }

    function clearStatus() {
        status.textContent = "";
        status.className = "qr-scan-message hidden";
    }

    function displayIndicators(items) {
        const list = document.getElementById("transaction-indicators");

        list.replaceChildren();

        if (!Array.isArray(items) || items.length === 0) {
            const item = document.createElement("li");
            item.textContent = "No indicators reported.";
            list.appendChild(item);
            return;
        }

        items.forEach((indicator) => {
            const item = document.createElement("li");
            item.textContent = String(indicator);
            list.appendChild(item);
        });
    }

    function displayResult(data) {
        const analysis = data?.analysis;

        if (!analysis || typeof analysis !== "object") {
            throw new Error("Unexpected response received from the server.");
        }

        const score = Number(analysis.risk_score);

        if (!Number.isFinite(score) || score < 0 || score > 100) {
            throw new Error("Invalid risk score returned by the server.");
        }

        document.getElementById("transaction-risk-score").textContent = score;

        document.getElementById("transaction-risk-level").textContent =
            analysis.risk_level || "Unknown";

        document.getElementById("transaction-result-amount").textContent =
            `₹${analysis.amount ?? "—"}`;

        document.getElementById("transaction-result-upi").textContent =
            analysis.recipient_upi_id || "—";

        document.getElementById("transaction-result-name").textContent =
            analysis.recipient_name || "—";

        document.getElementById("transaction-result-purpose").textContent =
            analysis.purpose || "—";

        document.getElementById("transaction-recommendation").textContent =
            analysis.recommendation || "Verify the payment independently.";

        displayIndicators(analysis.indicators);

        window.FT02ScanResults.save("transaction", {
            risk_score: score,
            risk_level: analysis.risk_level,
            indicators: analysis.indicators || []
        });

        result.classList.remove("hidden");

        if (data.saved_scan_id) {
            showStatus(
                `Analysis completed. Scan ID: ${data.saved_scan_id}`,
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

        const transactionAmount = amount.value.trim();

        if (!transactionAmount || Number(transactionAmount) <= 0) {
            showStatus("Enter a valid transaction amount.", "error");
            return;
        }

        const payload = {
            recipient_upi_id: recipientUpi.value.trim(),
            recipient_name: recipientName.value.trim(),
            amount: transactionAmount,
            purpose: purpose.value.trim(),
            payment_message: paymentMessage.value.trim()
        };

        button.disabled = true;
        button.textContent = "Analyzing Transaction...";

        try {
            const response = await fetch(
                `${API_BASE}/transaction/analyze`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "Authorization": `Bearer ${token}`
                    },
                    body: JSON.stringify(payload)
                }
            );

            const data = await response.json().catch(() => ({}));

            if (response.status === 401 || response.status === 403) {
                sessionStorage.removeItem("ft02_token");
                window.location.replace("/frontend/index.html");
                return;
            }

            if (!response.ok) {
                const detail = data.detail;

                throw new Error(
                    typeof detail === "string"
                        ? detail
                        : "Transaction analysis failed."
                );
            }

            displayResult(data);

        } catch (error) {
            showStatus(
                error.message || "Unable to connect to the server.",
                "error"
            );
        } finally {
            button.disabled = false;
            button.textContent = "Analyze Transaction";
        }
    });

})();
