import re

import requests



# === Mock Workday API endpoints ===
WORKDAY_API_BASE = "https://api.workday.example.com/hr"

def workday_update_role(user_email, role):
    print(f"[Workday API] Updating role for {user_email} to '{role}'")
    # response = requests.post(f"{WORKDAY_API_BASE}/updateRole", json={"email": user_email, "role": role})
    # return response.json()
    return {"status": "success", "action": "update_role", "email": user_email, "role": role}

def workday_update_supervisor(user_email, supervisor_name):
    print(f"[Workday API] Changing supervisor for {user_email} to '{supervisor_name}'")
    # response = requests.post(f"{WORKDAY_API_BASE}/updateSupervisor", json={"email": user_email, "supervisor": supervisor_name})
    # return response.json()
    return {"status": "success", "action": "update_supervisor", "email": user_email, "supervisor": supervisor_name}

# === NLP Parsing and Intent Extraction ===
def parse_command(command):

    
    # Extract entities
    emails = re.findall(r'[\w\.-]+@[\w\.-]+', command)
    roles = re.findall(r'\b(Project Manager|Software Engineer|Team Lead|Admin|HR Manager)\b', command, re.I)
    
    # Try to find supervisor names via "to <name>" after 'supervisor'
    supervisor_match = re.search(r'supervisor to (\b[A-Z][a-z]+(?:\s[A-Z][a-z]+)*)', command)
    supervisor = supervisor_match.group(1) if supervisor_match else None
    
    intents = []
    
    # Detect action for role assignment
    if re.search(r'\bgrant|assign|give\b.*role', command, re.I) and emails and roles:
        intents.append({
            "action": "update_role",
            "user_email": emails[0],
            "role": roles[0]
        })
    
    # Detect supervisor change
    if re.search(r'\bchange|update|modify\b.*supervisor', command, re.I) and emails and supervisor:
        intents.append({
            "action": "update_supervisor",
            "user_email": emails[0],
            "supervisor": supervisor
        })
    
    return intents

# === Intent Dispatcher ===
def execute_actions(intents):
    results = []
    for intent in intents:
        if intent["action"] == "update_role":
            results.append(workday_update_role(intent["user_email"], intent["role"]))
        elif intent["action"] == "update_supervisor":
            results.append(workday_update_supervisor(intent["user_email"], intent["supervisor"]))
    return results

# === Main ===
if __name__ == "__main__":
    command = "Grant Project Manager role to vinod.kumar@company.com and change his supervisor to Jane"
    
    intents = parse_command(command)
    print("Extracted intents:", intents)
    
    results = execute_actions(intents)
    print("Execution results:", results)
