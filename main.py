import logging
from src.incident_assistant import analyse_incident
from src.routing import route_incident


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

def main():
    incident = """
    Customers are unable to complete card payments.
    The payment API is returning HTTP 503 errors.
    The issue started 15 minutes ago and affects all UK customers.
    """

    try:
        result = analyse_incident(incident)

    except RuntimeError as error:
        print(f"Incident analysis failed: {error}")
        return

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