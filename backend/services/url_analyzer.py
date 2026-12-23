from urllib.parse import urlsplit
import ipaddress
import re
from difflib import SequenceMatcher

SUSPICIOUS_KEYWORDS = {
    "verify", "verification", "login", "account",
    "bank", "kyc", "wallet", "update", "secure",
    "password", "claim", "reward", "prize",
    "free", "offer", "bonus", "otp", "urgent",
    "suspended", "blocked", "refund", "payment",
    "credit", "debit", "rewards", "confirm"
}

SHORTENER_DOMAINS = {
    "bit.ly", "tinyurl.com", "t.co", "is.gd",
    "cutt.ly", "shorturl.at", "ow.ly",
    "tiny.cc", "rb.gy", "rebrand.ly"
}

# Known brands and their commonly used official domains.
# This is a heuristic list, not a complete domain verification service.
BRAND_DOMAINS = {
    "paypal": ["paypal.com"],
    "google": ["google.com"],
    "amazon": ["amazon.com", "amazon.in"],
    "sbi": ["sbi.co.in", "onlinesbi.sbi"],
    "hdfc": ["hdfcbank.com"],
    "icici": ["icicibank.com"],
    "axis": ["axisbank.com"],
    "kotak": ["kotak.com"],
    "phonepe": ["phonepe.com"],
    "paytm": ["paytm.com"],
    "gpay": ["google.com"],
    "npci": ["npci.org.in"]
}

SAFE_SUBDOMAIN_WORDS = {
    "www", "mail", "web", "m", "api", "cdn"
}

def _is_official_domain(hostname, domains):
    return any(
        hostname == domain or hostname.endswith("." + domain)
        for domain in domains
    )


def analyze_url(url: str) -> dict:

    if not isinstance(url, str) or not url.strip():
        raise ValueError("Please provide a valid URL.")

    url = url.strip()

    if len(url) > 2048:
        raise ValueError("URL is too long.")

    if re.search(r"\s", url):
        raise ValueError("URL must not contain spaces.")

    if not re.match(r"^https?://", url, re.IGNORECASE):
        url = "https://" + url

    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname

        if parsed.scheme not in ("http", "https"):
            raise ValueError("Only HTTP and HTTPS URLs are supported.")

        if not hostname or "." not in hostname:
            raise ValueError("Invalid URL or domain name.")

        hostname = hostname.lower().rstrip(".")

        if not hostname or any(
            not part or len(part) > 63
            for part in hostname.split(".")
        ):
            raise ValueError("Invalid domain name.")

        # Validate port if supplied.
        port = parsed.port

    except ValueError as error:
        raise ValueError(str(error))

    score = 0
    indicators = []

    def add_risk(points, reason):
        nonlocal score

        score += points

        if reason not in indicators:
            indicators.append(reason)

    parts = hostname.split(".")

    # 1. HTTP security check
    if parsed.scheme == "http":
        add_risk(15, "URL does not use HTTPS.")

    # 2. IP address detection
    try:
        ipaddress.ip_address(hostname)
        add_risk(
            35,
            "URL uses an IP address instead of a normal domain."
        )
    except ValueError:
        pass

    # 3. Username/password in URL
    if parsed.username or parsed.password:
        add_risk(
            30,
            "URL contains unusual username or password information."
        )

    # 4. Punycode detection
    if "xn--" in hostname:
        add_risk(
            30,
            "Domain contains punycode and may hide lookalike characters."
        )

    # 5. Excessive subdomains
    if len(parts) > 4:
        add_risk(
            15,
            "Domain contains an unusually large number of subdomains."
        )

    # 6. URL shortener detection
    if hostname in SHORTENER_DOMAINS:
        add_risk(
            20,
            "URL uses a known link-shortening service."
        )

    # 7. Suspicious hostname keywords
    found_host_keywords = sorted({
        keyword
        for keyword in SUSPICIOUS_KEYWORDS
        if keyword in hostname
    })

    if found_host_keywords:
        add_risk(
            min(30, len(found_host_keywords) * 10),
            "Suspicious words in domain: "
            + ", ".join(found_host_keywords)
        )

    # 8. Suspicious words in subdomains
    if len(parts) > 2:
        subdomain_text = " ".join(parts[:-2])

        found_subdomain_keywords = [
            keyword for keyword in SUSPICIOUS_KEYWORDS
            if keyword in subdomain_text
        ]

        if found_subdomain_keywords:
            add_risk(
                20,
                "Suspicious words appear in the subdomain "
                "while the main domain is separate."
            )

    # 9. Known brand impersonation
    for brand, official_domains in BRAND_DOMAINS.items():

        if brand in parts and not _is_official_domain(
            hostname, official_domains
        ):
            add_risk(
                35,
                f"Possible {brand.upper()} brand impersonation."
            )

    # 10. Similar-looking brand domain detection
    domain_label = parts[-2] if len(parts) >= 2 else ""

    ignored_labels = {
        "www", "secure", "login", "online",
        "account", "verify", "bank"
    }

    if domain_label not in ignored_labels:

        for brand in BRAND_DOMAINS:

            similarity = SequenceMatcher(
                None, domain_label, brand
            ).ratio()

            if (
                similarity >= 0.80
                and domain_label != brand
                and len(domain_label) >= 4
            ):
                add_risk(
                    25,
                    f"Domain name resembles the brand {brand.upper()}."
                )

    # 11. Suspicious URL path and query
    searchable_text = (
        parsed.path + " " + parsed.query
    ).lower()

    found_path_keywords = sorted({
        keyword
        for keyword in SUSPICIOUS_KEYWORDS
        if keyword in searchable_text
    })

    if found_path_keywords:
        add_risk(
            min(12, len(found_path_keywords) * 4),
            "Suspicious words in URL path or query: "
            + ", ".join(found_path_keywords)
        )

    # 12. Excessive URL length
    if len(url) > 150:
        add_risk(
            10,
            "URL is unusually long."
        )

    # 13. Unusual non-standard port
    if port is not None and port not in (80, 443):
        add_risk(
            10,
            "URL uses a non-standard web port."
        )

    # Final score
    score = min(score, 100)

    if score >= 60:
        risk_level = "High"
        recommendation = (
            "Avoid opening this link. Do not enter passwords, "
            "OTPs or banking details. Verify through official channels."
        )

    elif score >= 30:
        risk_level = "Medium"
        recommendation = (
            "This URL contains suspicious characteristics. "
            "Verify the domain carefully before interacting with it."
        )

    else:
        risk_level = "Low"
        recommendation = (
            "No major warning signs were detected by these rules. "
            "This does not guarantee that the website is safe."
        )

    if not indicators:
        indicators.append(
            "No configured suspicious URL patterns detected."
        )

    return {
        "url": url,
        "risk_score": score,
        "risk_level": risk_level,
        "indicators": indicators,
        "recommendation": recommendation
    }