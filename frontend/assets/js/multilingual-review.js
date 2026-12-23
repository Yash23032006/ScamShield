(() => {
    "use strict";

    const API_BASE = "/api";
    const token = sessionStorage.getItem("ft02_token");
    const PAGE_SIZE = 1;

    if (!token) {
        window.location.replace("/frontend/index.html");
        return;
    }

    const elements = {
        status: document.getElementById("review-status"),
        accessError: document.getElementById("review-access-error"),

        total: document.getElementById("review-total"),
        pending: document.getElementById("review-pending"),
        approved: document.getElementById("review-approved"),
        rejected: document.getElementById("review-rejected"),

        language: document.getElementById("review-language"),
        filterStatus: document.getElementById("review-filter-status"),
        refresh: document.getElementById("review-refresh-btn"),

        messageCard: document.getElementById("review-message-card"),

        previous: document.getElementById("review-previous-btn"),
        next: document.getElementById("review-next-btn"),
        pageInfo: document.getElementById("review-page-info")
    };

    let offset = 0;
    let currentTotal = 0;
    let loading = false;

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        })[character]);
    }

    function showStatus(message, type = "success") {
        if (!elements.status) return;

        elements.status.className = `review-alert ${type}`;
        elements.status.textContent = message;
        elements.status.classList.remove("hidden");
    }

    function hideStatus() {
        if (!elements.status) return;
        elements.status.classList.add("hidden");
    }

    function showAccessDenied() {
        if (elements.accessError) {
            elements.accessError.textContent =
                "Access denied. Your account is authenticated but is not authorized to review dataset records. Contact the project administrator to request reviewer access.";
            elements.accessError.classList.remove("hidden");
        }

        if (elements.messageCard) {
            elements.messageCard.innerHTML = `
                <div class="review-empty-state">
                    <h3>Reviewer access required</h3>
                    <p>Your account does not have permission to access this review queue.</p>
                </div>
            `;
        }

        [elements.previous, elements.next].forEach(button => {
            if (button) button.disabled = true;
        });
    }

    async function apiRequest(path, options = {}) {
        const response = await fetch(`${API_BASE}${path}`, {
            ...options,
            headers: {
                "Authorization": `Bearer ${token}`,
                ...(options.body ? { "Content-Type": "application/json" } : {}),
                ...options.headers
            }
        });

        if (response.status === 401) {
            sessionStorage.removeItem("ft02_token");
            window.location.replace("/frontend/index.html");
            throw new Error("Your session has expired. Please log in again.");
        }

        if (response.status === 403) {
            showAccessDenied();
            throw new Error("Reviewer access is not authorized.");
        }

        const data = await response.json().catch(() => ({}));

        if (!response.ok) {
            const detail = data.detail;
            const message = typeof detail === "string"
                ? detail
                : "The request could not be completed.";

            throw new Error(message);
        }

        return data;
    }

    function updateStats(summary) {
        if (elements.total) {
            elements.total.textContent = summary.total ?? 0;
        }

        if (elements.pending) {
            elements.pending.textContent = summary.pending ?? 0;
        }

        if (elements.approved) {
            elements.approved.textContent = summary.approved ?? 0;
        }

        if (elements.rejected) {
            elements.rejected.textContent = summary.rejected ?? 0;
        }
    }

    async function loadSummary() {
        const summary = await apiRequest(
            "/multilingual-review/summary"
        );

        updateStats(summary);
    }

    function renderEmptyState(message) {
        if (!elements.messageCard) return;

        elements.messageCard.innerHTML = `
            <div class="review-empty-state">
                <h3>No records found</h3>
                <p>${escapeHTML(message)}</p>
            </div>
        `;
    }

    function renderMessage(item) {
        const status = String(item.reviewer_status || "pending").toLowerCase();

        const sourceLabel = escapeHTML(item.source_label);
        const language = escapeHTML(item.language);
        const auditAction = escapeHTML(item.audit_action);
        const sourceId = escapeHTML(item.source_id);
        const message = escapeHTML(item.message);

        let decisionSection = "";

        if (status === "pending") {
            decisionSection = `
                <form id="review-decision-form">
                    <h3 class="review-decision-title">
                        Submit human review decision
                    </h3>

                    <textarea
                        id="review-notes"
                        class="review-notes"
                        maxlength="2000"
                        minlength="1"
                        required
                        placeholder="Explain why you classified this message. Notes are required."
                    ></textarea>

                    <div class="review-decision-buttons">
                        <button
                            type="button"
                            class="review-decision-btn review-scam-btn"
                            data-decision="scam"
                        >
                            Mark as Scam
                        </button>

                        <button
                            type="button"
                            class="review-decision-btn review-legitimate-btn"
                            data-decision="legitimate"
                        >
                            Mark as Legitimate
                        </button>

                        <button
                            type="button"
                            class="review-decision-btn review-reject-btn"
                            data-decision="rejected"
                        >
                            Reject Record
                        </button>
                    </div>
                </form>
            `;
        } else {
            decisionSection = `
                <div class="review-previous-decision">
                    <strong>Review status:</strong>
                    ${escapeHTML(status)}
                    <br>
                    <strong>Reviewer label:</strong>
                    ${escapeHTML(item.reviewer_label || "None")}
                    <br>
                    <strong>Reviewer notes:</strong>
                    ${escapeHTML(item.reviewer_notes || "No notes")}
                </div>
            `;
        }

        elements.messageCard.innerHTML = `
            <article class="review-message-card">
                <div class="review-message-header">
                    <span class="review-message-id">
                        Source ID: ${sourceId}
                    </span>

                    <div class="review-badges">
                        <span class="review-badge">
                            ${escapeHTML(status)}
                        </span>

                        <span class="review-badge">
                            ${language}
                        </span>
                    </div>
                </div>

                <p class="review-message-label">
                    Original message
                </p>

                <div class="review-message-content">${message}</div>

                <div class="review-source-details">
                    <div class="review-detail">
                        <span>Original dataset label</span>
                        <strong>${sourceLabel}</strong>
                    </div>

                    <div class="review-detail">
                        <span>Audit action</span>
                        <strong>${auditAction}</strong>
                    </div>
                </div>

                ${decisionSection}
            </article>
        `;

        const form = document.getElementById("review-decision-form");

        if (form) {
            form.querySelectorAll("[data-decision]").forEach(button => {
                button.addEventListener("click", () => {
                    submitDecision(button.dataset.decision, item.source_id);
                });
            });
        }
    }

    function updatePagination() {
        const currentPage = currentTotal === 0
            ? 0
            : Math.floor(offset / PAGE_SIZE) + 1;

        const totalPages = Math.ceil(currentTotal / PAGE_SIZE);

        if (elements.pageInfo) {
            elements.pageInfo.textContent =
                `Page ${currentPage} of ${totalPages}`;
        }

        if (elements.previous) {
            elements.previous.disabled = loading || offset <= 0;
        }

        if (elements.next) {
            elements.next.disabled =
                loading || offset + PAGE_SIZE >= currentTotal;
        }
    }

    async function loadMessages() {
        if (loading) return;

        loading = true;
        hideStatus();
        updatePagination();

        if (elements.messageCard) {
            elements.messageCard.innerHTML = `
                <div class="review-empty-state">
                    <p>Loading review records...</p>
                </div>
            `;
        }

        try {
            const params = new URLSearchParams({
                limit: String(PAGE_SIZE),
                offset: String(offset)
            });

            const status = elements.filterStatus?.value || "pending";
            const language = elements.language?.value || "";

            params.set("status", status);

            if (language) {
                params.set("language", language);
            }

            const result = await apiRequest(
                `/multilingual-review/messages?${params.toString()}`
            );

            const messages = Array.isArray(result)
                ? result
                : result.messages || result.items || [];

            currentTotal = Array.isArray(result)
                ? messages.length
                : Number(result.total ?? messages.length);

            if (messages.length === 0 && offset > 0) {
                offset = Math.max(0, offset - PAGE_SIZE);
                loading = false;
                return loadMessages();
            }

            if (messages.length === 0) {
                renderEmptyState(
                    "There are no records matching the selected filters."
                );
            } else {
                renderMessage(messages[0]);
            }

        } catch (error) {
            if (!elements.accessError?.classList.contains("hidden")) {
                // Access denied is already displayed.
            } else if (!error.message.includes("session has expired")) {
                showStatus(error.message, "error");
                renderEmptyState("Unable to load review records.");
            }
        } finally {
            loading = false;
            updatePagination();
        }
    }

    async function submitDecision(decision, sourceId) {
        const notesElement = document.getElementById("review-notes");
        const notes = notesElement?.value.trim() || "";

        if (!notes) {
            showStatus(
                "Reviewer notes are required before submitting a decision.",
                "error"
            );
            notesElement?.focus();
            return;
        }

        const buttons = elements.messageCard.querySelectorAll(
            "[data-decision]"
        );

        buttons.forEach(button => {
            button.disabled = true;
        });

        try {
            await apiRequest(
                `/multilingual-review/messages/${encodeURIComponent(sourceId)}`,
                {
                    method: "PATCH",
                    body: JSON.stringify({
                        decision,
                        notes
                    })
                }
            );

            showStatus(
                `Review decision submitted successfully: ${decision}.`,
                "success"
            );

            await loadSummary();
            await loadMessages();

        } catch (error) {
            if (!elements.accessError?.classList.contains("hidden")) {
                return;
            }

            showStatus(error.message, "error");

            buttons.forEach(button => {
                button.disabled = false;
            });
        }
    }

    elements.refresh?.addEventListener("click", async () => {
        if (loading) return;

        try {
            await loadSummary();
            await loadMessages();
            showStatus("Review queue refreshed.", "success");
        } catch (error) {
            if (elements.accessError?.classList.contains("hidden")) {
                showStatus(error.message, "error");
            }
        }
    });

    elements.previous?.addEventListener("click", () => {
        if (offset >= PAGE_SIZE && !loading) {
            offset -= PAGE_SIZE;
            loadMessages();
        }
    });

    elements.next?.addEventListener("click", () => {
        if (offset + PAGE_SIZE < currentTotal && !loading) {
            offset += PAGE_SIZE;
            loadMessages();
        }
    });

    elements.language?.addEventListener("change", () => {
        offset = 0;
        loadMessages();
    });

    elements.filterStatus?.addEventListener("change", () => {
        offset = 0;
        loadMessages();
    });

    async function initialize() {
        try {
            await loadSummary();
            await loadMessages();
        } catch (error) {
            if (!elements.accessError?.classList.contains("hidden")) {
                return;
            }

            if (!error.message.includes("session has expired")) {
                showStatus(error.message, "error");
            }
        }
    }

    initialize();
})();
