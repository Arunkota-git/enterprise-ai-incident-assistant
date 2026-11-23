import logging
from src.incident_assistant import analyse_incident
from src.routing import route_incident


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

def main():
    incident = """
    Payment API is returning HTTP 503 errors for UK customers
    and customers cannot complete card payments.

    Database requests appear to be timing out.

    Investigate the live system, check whether a recent deployment
    may be involved, and use the approved production runbook to
    recommend the immediate engineering action.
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