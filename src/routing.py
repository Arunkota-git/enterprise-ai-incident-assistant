def route_incident(severity: str) -> str:
    if severity == "Critical":
        return "PAGE_ON_CALL"

    if severity == "High":
        return "CREATE_URGENT_TICKET"

    if severity == "Medium":
        return "ADD_TO_SUPPORT_QUEUE"

    return "LOG_AND_MONITOR"