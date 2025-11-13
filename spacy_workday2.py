import spacy
from spacy.matcher import Matcher

# Load English NLP model
nlp = spacy.load("en_core_web_sm")

# === Mock Workday API endpoints ===
def workday_update_role(user_email, role):
    print(f"[Workday API] Updating role for {user_email} to '{role}'")
    return {"status": "success", "action": "update_role", "email": user_email, "role": role}

def workday_update_supervisor(user_email, supervisor_name):
    print(f"[Workday API] Changing supervisor for {user_email} to '{supervisor_name}'")
    return {"status": "success", "action": "update_supervisor", "email": user_email, "supervisor": supervisor_name}

# === NLP-Based Parser ===
def parse_command(command):
    doc = nlp(command)
    matcher = Matcher(nlp.vocab)
    intents = []

    # Pattern 1: Grant/Assign/Give <ROLE> role to <EMAIL>
    role_pattern = [
        {"LOWER": {"IN": ["grant", "assign", "give"]}},
        {"ENT_TYPE": "ORG", "OP": "?"},
        {"IS_ALPHA": True, "OP": "+"},     # role name (e.g., Project Manager)
        {"LOWER": "role"},
        {"LOWER": "to"},
        {"LIKE_EMAIL": True}
    ]
    matcher.add("UPDATE_ROLE", [role_pattern])

    # Pattern 2: Change/Update supervisor to <NAME>
    supervisor_pattern = [
        {"LOWER": {"IN": ["change", "update", "modify"]}},
        {"LOWER": "his", "OP": "?"},
        {"LOWER": "her", "OP": "?"},
        {"LOWER": "supervisor"},
        {"LOWER": "to"},
        {"ENT_TYPE": "PERSON", "OP": "+"}
    ]
    matcher.add("UPDATE_SUPERVISOR", [supervisor_pattern])

    matches = matcher(doc)

    # Extract semantic elements
    user_email = next((ent.text for ent in doc.ents if ent.label_ == "EMAIL"), None)
    role = None
    supervisor = None

    for match_id, start, end in matches:
        rule_id = nlp.vocab.strings[match_id]
        span = doc[start:end]

        if rule_id == "UPDATE_ROLE":
            # Extract role between verb and 'role'
            tokens = [t.text for t in span if t.text.lower() not in ["grant", "assign", "give", "role", "to"]]
            role = " ".join(tokens).strip()
            intents.append({
                "action": "update_role",
                "user_email": user_email,
                "role": role
            })

        elif rule_id == "UPDATE_SUPERVISOR":
            person_ents = [ent.text for ent in span.ents if ent.label_ == "PERSON"]
            supervisor = person_ents[0] if person_ents else None
            intents.append({
                "action": "update_supervisor",
                "user_email": user_email,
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

# === Main Test ===
if __name__ == "__main__":
    command = "Grant Project Manager role to john.doe@company and change his supervisor to Jane"
    intents = parse_command(command)
    print("Extracted intents:", intents)
    results = execute_actions(intents)
    print("Execution results:", results)
