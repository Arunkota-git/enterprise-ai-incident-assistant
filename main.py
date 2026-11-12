from src.incident_assistant import analyse_incident
from src.routing import route_incident


def main():
    incident = """
    Customers are unable to complete card payments.
    The payment API is returning HTTP 503 errors.
    The issue started 15 minutes ago and affects all UK customers.
    """

    result = analyse_incident(incident)

    action = route_incident(result.severity)

    print("\nAI INCIDENT ANALYSIS")
    print("--------------------")
    print(f"Summary: {result.summary}")
    print(f"Severity: {result.severity}")
    print(f"Category: {result.category}")
    print(f"Recommended action: {result.recommended_action}")
    print(f"System action: {action}")


if __name__ == "__main__":
    main()