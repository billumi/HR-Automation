import re
import uuid
from typing import List, Dict, Any, Optional

# --- MOCK HR DATABASE AND BUSINESS LOGIC DATA ---
# In a real system, these would be external database or HR system API endpoints.
EMPLOYEES = {
    "john.doe@company": {"id": "HR1234", "name": "John Doe", "current_role": "Analyst", "supervisor_id": "HR9999"},
    "jane.smith@company": {"id": "HR9876", "name": "Jane Smith", "current_role": "Director", "supervisor_id": "HR0001"},
    "alice.admin@company": {"id": "HR0001", "name": "Alice Admin", "current_role": "HR Manager", "supervisor_id": "HR0001"},
    # We use IDs for lookups as well
    "HR1234": {"id": "HR1234", "name": "John Doe", "current_role": "Analyst", "supervisor_id": "HR9999"},
    "HR9876": {"id": "HR9876", "name": "Jane Smith", "current_role": "Director", "supervisor_id": "HR0001"},
    "HR0001": {"id": "HR0001", "name": "Alice Admin", "current_role": "HR Manager", "supervisor_id": "HR0001"},
}

ROLES = ["Project Manager", "Analyst", "Director", "HR Manager", "Software Engineer"]

# Permissions: Only HR Managers can change roles and supervisors.
USER_PERMISSIONS = {
    "HR0001": {"can_change_role": True, "can_change_supervisor": True},
    "HR1234": {"can_change_role": False, "can_change_supervisor": False},
}


# --- STAGE 1: NATURAL LANGUAGE UNDERSTANDING (NLU) LAYER (SIMULATING TRANSFORMER OUTPUT) ---

def nlu_parser(user_query: str) -> Dict[str, Any]:
    """
    Simulates the output of a fine-tuned transformer model (Intent Recognition & NER).
    The transformer model's job is to extract Intents and Entities regardless of phrasing.
    """
    print(f"\n[STAGE 1: NLU] Analyzing query: '{user_query}' (Simulating Transformer)")

    # 1. Intent Recognition and Entity Extraction (Mocked Output Structure)
    intents = []
    entities = {}

    # Check for Change Role intent and extract role
    if re.search(r'grant|change\s+role|promote|demote', user_query, re.IGNORECASE):
        intents.append("Change_Role")
        for role in ROLES:
            if role in user_query:
                entities['New_Role'] = role
                break
    
    # Check for Change Supervisor intent and extract supervisor name
    if re.search(r'change\s+supervisor|report\s+to', user_query, re.IGNORECASE):
        intents.append("Change_Supervisor")
        supervisor_match = re.search(r'supervisor\s+to\s+([A-Za-z\s]+)', user_query, re.IGNORECASE)
        if supervisor_match:
            entities['New_Supervisor_Name'] = supervisor_match.group(1).strip()

    # Target Employee (Find the email entity)
    email_match = re.search(r'to\s+([\w\.-]+@company)', user_query, re.IGNORECASE)
    if email_match:
        entities['Target_Employee_Email'] = email_match.group(1).lower()
        
    if not intents:
        return {"error": "Intent Not Recognized"}
        
    nlu_output = {
        "intents": intents,
        "entities": entities
    }
    print(f"[STAGE 1: NLU] Output: {nlu_output}")
    return nlu_output


# --- UTILITY FUNCTION FOR CANONICALIZATION ---

def get_employee_id(identifier: str) -> Optional[str]:
    """Resolves employee email or name to canonical HR ID."""
    if "@" in identifier:
        # Check against emails
        return EMPLOYEES.get(identifier, {}).get("id")
    # Simple name matching
    for emp in EMPLOYEES.values():
        if emp.get("name", "").lower() == identifier.lower():
            return emp.get("id")
    return None


# --- STAGE 2: STATE MANAGEMENT AND VALIDATION LAYER ---

def validate_and_canonicalize(nlu_output: Dict[str, Any], current_user_id: str) -> Dict[str, Any]:
    """
    Validates business logic, checks permissions, and converts entities to canonical IDs.
    """
    print("\n[STAGE 2: VALIDATION] Starting validation and canonicalization...")
    if nlu_output.get("error"):
        return {"status": "error", "message": f"NLU Error: {nlu_output['error']}"}

    entities = nlu_output['entities']
    validated_actions: List[Dict[str, Any]] = []
    target_id = None
    
    # 1. Canonicalize Target Employee
    target_email = entities.get("Target_Employee_Email")
    if target_email:
        target_id = get_employee_id(target_email)
        if not target_id:
            return {"status": "error", "message": f"Validation Error: Target employee email '{target_email}' not found."}
        print(f"  -> Canonicalized Target Employee: {target_email} -> {target_id}")
    else:
        return {"status": "error", "message": "Validation Error: Target employee not specified."}


    # 2. Check User Permissions (Business Logic Validation)
    user_perms = USER_PERMISSIONS.get(current_user_id, {})
    
    # 3. Process Intents and Canonicalize parameters
    
    # --- Change Role Intent ---
    if "Change_Role" in nlu_output['intents']:
        if not user_perms.get("can_change_role", False):
             return {"status": "error", "message": f"Permission Denied: User {current_user_id} cannot change roles."}

        new_role = entities.get("New_Role")
        if not new_role or new_role not in ROLES:
            return {"status": "error", "message": f"Validation Error: Invalid or unrecognized role '{new_role}'."}

        validated_actions.append({
            "action_id": str(uuid.uuid4()),
            "type": "UpdateRole",
            "target_id": target_id,
            "new_role": new_role
        })
        print(f"  -> Validated Action: UpdateRole for {target_id} to {new_role}")

    # --- Change Supervisor Intent ---
    if "Change_Supervisor" in nlu_output['intents']:
        if not user_perms.get("can_change_supervisor", False):
             return {"status": "error", "message": f"Permission Denied: User {current_user_id} cannot change supervisors."}
             
        supervisor_name = entities.get("New_Supervisor_Name")
        new_supervisor_id = get_employee_id(supervisor_name)
        
        if not new_supervisor_id:
            return {"status": "error", "message": f"Validation Error: Supervisor name '{supervisor_name}' could not be resolved to an ID."}
        
        validated_actions.append({
            "action_id": str(uuid.uuid4()),
            "type": "UpdateSupervisor",
            "target_id": target_id,
            "new_supervisor_id": new_supervisor_id
        })
        print(f"  -> Validated Action: UpdateSupervisor for {target_id} to {new_supervisor_id}")

    if not validated_actions:
        return {"status": "error", "message": "No valid actions were generated from the query."}
        
    return {"status": "success", "actions": validated_actions}


# --- STAGE 3: ACTION EXECUTION LAYER ---

def execute_hr_actions(validated_result: Dict[str, Any]) -> str:
    """
    Simulates calling the backend HR system APIs and handles transaction logic.
    """
    print("\n[STAGE 3: EXECUTION] Starting HR action execution...")

    if validated_result["status"] == "error":
        return f"Execution Failed Pre-Validation: {validated_result['message']}"

    actions = validated_result["actions"]
    successful_updates = []
    failed_updates = []
    
    # In a real system, you would set a database transaction here or use a SAGA pattern
    # to ensure atomicity (all or nothing) for compound commands.

    for action in actions:
        action_type = action["type"]
        target_id = action["target_id"]
        
        try:
            # Simulate an external HR system API call
            
            if action_type == "UpdateRole":
                new_role = action["new_role"]
                
                if target_id not in EMPLOYEES or new_role not in ROLES:
                    raise ValueError("Target ID or Role is invalid.")

                # Perform update on mock data (Simulation of persistence)
                EMPLOYEES[target_id]["current_role"] = new_role
                # Update email-keyed entry as well
                email_key = next((k for k, v in EMPLOYEES.items() if v.get('id') == target_id and '@' in k), None)
                if email_key:
                    EMPLOYEES[email_key]["current_role"] = new_role
                    
                successful_updates.append(f"Role updated to '{new_role}' for {target_id}")

            elif action_type == "UpdateSupervisor":
                new_supervisor_id = action["new_supervisor_id"]
                
                if target_id not in EMPLOYEES or new_supervisor_id not in EMPLOYEES:
                    raise ValueError("Target ID or Supervisor ID is invalid.")
                    
                # Perform update on mock data (Simulation of persistence)
                EMPLOYEES[target_id]["supervisor_id"] = new_supervisor_id
                # Update email-keyed entry as well
                email_key = next((k for k, v in EMPLOYEES.items() if v.get('id') == target_id and '@' in k), None)
                if email_key:
                    EMPLOYEES[email_key]["supervisor_id"] = new_supervisor_id
                
                successful_updates.append(f"Supervisor updated to '{new_supervisor_id}' for {target_id}")

        except Exception as e:
            # Transaction Management: Log error and flag failure
            failed_updates.append(f"Action '{action_type}' failed: {str(e)}")
            
    # Final Confirmation and Feedback
    if failed_updates:
        print(f"\nExecution Summary (ATTENTION REQUIRED):")
        print(f"Successful Actions: {len(successful_updates)}")
        print(f"Failed Actions: {len(failed_updates)}")
        return f"Partial Success/Failure. {'; '.join(successful_updates)}. **Errors occurred: {'; '.join(failed_updates)}**"
    
    return f"Execution Complete. All {len(successful_updates)} actions processed successfully. Details: {'; '.join(successful_updates)}"

# --- MAIN EXECUTION FLOW ---

def run_pipeline(query: str, acting_user_email: str):
    """
    Runs the full HR Action Automation pipeline.
    """
    print("=" * 70)
    print(f"USER INPUT: {query}")
    
    # Identify the user ID of the person issuing the command (for permission checks)
    acting_user_id = get_employee_id(acting_user_email)
    if not acting_user_id:
        print(f"ERROR: Cannot find user ID for '{acting_user_email}'. Aborting.")
        return

    # STAGE 1: NLU (Simulates Transformer Output)
    nlu_output = nlu_parser(query)

    # STAGE 2: Validation and Canonicalization
    validated_result = validate_and_canonicalize(nlu_output, acting_user_id)
    
    # STAGE 3: Action Execution
    final_result = execute_hr_actions(validated_result)
    
    print("\n" + "=" * 70)
    print(f"FINAL SYSTEM MESSAGE: {final_result}")
    print("=" * 70)
    
    # Show the current state of the mock database after execution
    print("\nMOCK HR SYSTEM STATE (John Doe):")
    # Show the employee record to verify updates
    print(EMPLOYEES.get("john.doe@company"))
    

if __name__ == '__main__':
    # 1. Run the primary example: Successful compound action by an authorized user (Alice Admin).
    print("--- SCENARIO 1: SUCCESSFUL COMPOUND ACTION (Executed by HR Manager) ---")
    query_1 = "Grant Project Manager Role to john.doe@company and change his supervisor to Jane Smith"
    run_pipeline(query_1, "alice.admin@company")

    # 2. Run a scenario that should fail due to lack of user permission.
    print("\n\n--- SCENARIO 2: PERMISSION DENIED FAILURE (Executed by John Doe) ---")
    query_2 = "Change supervisor for john.doe@company to Alice Admin"
    run_pipeline(query_2, "john.doe@company")
    
    # 3. Run a scenario that fails validation (invalid role).
    print("\n\n--- SCENARIO 3: VALIDATION FAILURE (Invalid Entity) ---")
    query_3 = "Grant Space Cowboy Role to john.doe@company"
    run_pipeline(query_3, "alice.admin@company")
    
