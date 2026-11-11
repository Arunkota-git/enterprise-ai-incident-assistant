from src.incident_assistant import analyse_incident


def main():
    incident = """
    Customers are unable to complete card payments.
    The payment API is returning HTTP 503 errors.
    The issue started 15 minutes ago and affects all UK customers.
    """

    result = analyse_incident(incident)

    print("\nAI INCIDENT ANALYSIS")
    print("--------------------")
    print(f"Summary: {result.summary}")
    print(f"Severity: {result.severity}")
    print(f"Category: {result.category}")
    print(
        f"Recommended action: "
        f"{result.recommended_action}"
    )


if __name__ == "__main__":
    main()