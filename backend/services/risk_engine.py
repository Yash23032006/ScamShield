import math
def calculate_unified_risk(
    text_result: dict | None = None,
    url_result: dict | None = None,
    qr_result: dict | None = None,
    social_result: dict | None = None,
    transaction_result: dict | None = None
) -> dict:

    results = {
        "text": text_result,
        "url": url_result,
        "qr": qr_result,
        "social_engineering": social_result,
        "transaction": transaction_result
    }

    available_scores = []
    indicators = []
    seen_indicators = set()
    modules_analyzed = []

    for module_name, result in results.items():

        if result is None:
            continue

        if not isinstance(result, dict):
            raise ValueError(
                f"Invalid analysis result from {module_name}"
            )

        # Every supplied module result must contain a risk score.
        if "risk_score" not in result:
            raise ValueError(
                f"Missing risk score from {module_name}"
            )

        score = result["risk_score"]

        if isinstance(score, bool) or not isinstance(score, (int, float)):
            raise ValueError(
                f"Invalid risk score from {module_name}"
            )

        if not math.isfinite(score) or not 0 <= score <= 100:
            raise ValueError(
                f"Invalid risk score from {module_name}"
            )

        available_scores.append(float(score))
        modules_analyzed.append(module_name)

        module_indicators = result.get("indicators", [])

        if not isinstance(module_indicators, list):
            raise ValueError(
                f"Invalid indicators from {module_name}"
            )

        for item in module_indicators:

            if isinstance(item, dict):

                description = item.get("description")

                if description is None:
                    description = item.get("technique")

                if not isinstance(description, str) or not description.strip():
                    raise ValueError(
                        f"Invalid indicator from {module_name}"
                    )

            elif isinstance(item, str):
                description = item

                if not description.strip():
                    raise ValueError(
                        f"Invalid indicator from {module_name}"
                    )

            else:
                raise ValueError(
                    f"Invalid indicator from {module_name}"
                )

            description = description.strip()
            normalized = description.casefold()

            if normalized in seen_indicators:
                continue

            seen_indicators.add(normalized)

            indicators.append({
                "source": module_name,
                "description": description
            })

    if not available_scores:
        raise ValueError(
            "No valid analysis results provided."
        )

    # Use the highest module score, not the sum.
    final_score = round(max(available_scores))

    if final_score >= 60:
        risk_level = "High"
        recommendation = (
            "Do not share OTPs, PINs or passwords. "
            "Do not make the payment. Verify through official channels."
        )

    elif final_score >= 30:
        risk_level = "Medium"
        recommendation = (
            "Be cautious. Verify the sender, website and payment details "
            "before taking action."
        )

    else:
        risk_level = "Low"
        recommendation = (
            "No major warning indicators were detected by the available "
            "checks. Still verify unexpected requests independently."
        )

    return {
        "risk_score": final_score,
        "risk_level": risk_level,
        "modules_analyzed": modules_analyzed,
        "indicators": indicators,
        "recommendation": recommendation,
        "disclaimer": (
            "This is a prototype risk assessment, not a guarantee "
            "that content is safe or fraudulent."
        )
    }