ISSUE_TYPES = [
    "electrical", "plumbing", "hvac", "cleaning", "it_network",
    "security", "structural", "furniture", "pest_control", "other",
]
PRIORITIES = ["low", "medium", "high", "critical"]
STATUSES = ["open", "in_progress", "resolved", "closed"]

TEAM_BY_ISSUE = {
    "electrical": "Electrical Team",
    "plumbing": "Plumbing Team",
    "hvac": "HVAC Team",
    "cleaning": "Housekeeping Team",
    "it_network": "IT Support Team",
    "security": "Security Team",
    "structural": "Civil Works Team",
    "furniture": "Carpentry Team",
    "pest_control": "Pest Control Team",
    "other": "General Maintenance Team",
}
TEAMS = sorted(set(TEAM_BY_ISSUE.values()))
