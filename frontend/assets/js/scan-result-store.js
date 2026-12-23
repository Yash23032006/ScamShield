(() => {
    "use strict";

    const STORAGE_PREFIX = "ft02_unified_";

    const MODULE_KEYS = {
        text: "text_result",
        url: "url_result",
        qr: "qr_result",
        social: "social_result",
        social_engineering: "social_result",
        transaction: "transaction_result"
    };

    function save(moduleName, analysis) {
        const key = MODULE_KEYS[moduleName];

        if (!key) {
            throw new Error("Unknown scan module.");
        }

        if (!analysis || typeof analysis !== "object") {
            throw new Error("Invalid scan result.");
        }

        const score = Number(analysis.risk_score);

        if (!Number.isFinite(score) || score < 0 || score > 100) {
            throw new Error("Invalid scan risk score.");
        }

        const indicators = Array.isArray(analysis.indicators)
            ? analysis.indicators
            : [];

        const safeResult = {
            risk_score: score,
            risk_level: analysis.risk_level || "Unknown",
            indicators: indicators
        };

        sessionStorage.setItem(
            STORAGE_PREFIX + key,
            JSON.stringify(safeResult)
        );

        window.dispatchEvent(
            new CustomEvent("ft02:scan-results-updated")
        );
    }

    function getPayload() {
        const payload = {};

        for (const key of Object.values(MODULE_KEYS)) {
            const storageKey = STORAGE_PREFIX + key;
            const stored = sessionStorage.getItem(storageKey);

            if (!stored || payload[key] !== undefined) {
                continue;
            }

            try {
                const parsed = JSON.parse(stored);

                if (
                    parsed &&
                    typeof parsed === "object" &&
                    Number.isFinite(parsed.risk_score) &&
                    parsed.risk_score >= 0 &&
                    parsed.risk_score <= 100
                ) {
                    payload[key] = parsed;
                }
            } catch {
                sessionStorage.removeItem(storageKey);
            }
        }

        return payload;
    }

    function clear(moduleName) {
        const key = MODULE_KEYS[moduleName];

        if (key) {
            sessionStorage.removeItem(STORAGE_PREFIX + key);
        }

        window.dispatchEvent(
            new CustomEvent("ft02:scan-results-updated")
        );
    }

    function clearAll() {
        for (const key of new Set(Object.values(MODULE_KEYS))) {
            sessionStorage.removeItem(STORAGE_PREFIX + key);
        }

        window.dispatchEvent(
            new CustomEvent("ft02:scan-results-updated")
        );
    }

    window.FT02ScanResults = {
        save,
        getPayload,
        clear,
        clearAll
    };
})();