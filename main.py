from mcp.server.fastmcp import FastMCP
from datetime import datetime
import json
import os

mcp = FastMCP("leave-manager", json_response=True)

# -----------------------------
# FILE PATHS
# -----------------------------
EMP_FILE = "C:\\Users\\HP\\mcptesting\\employees.json"
LEAVE_FILE = "C:\\Users\\HP\\mcptesting\\leaves.json"

# -----------------------------
# LOAD / SAVE HELPERS
# -----------------------------
def load_data():
    global employees, leave_requests, leave_id_counter

    if os.path.exists(EMP_FILE):
        with open(EMP_FILE, "r") as f:
            employees = json.load(f)
    else:
        employees = {}

    if os.path.exists(LEAVE_FILE):
        with open(LEAVE_FILE, "r") as f:
            leave_requests = json.load(f)
    else:
        leave_requests = []

    # auto-calc leave_id_counter
    leave_id_counter = (
        max([req["leave_id"] for req in leave_requests], default=0) + 1
    )


def save_employees():
    with open(EMP_FILE, "w") as f:
        json.dump(employees, f, indent=4)


def save_leaves():
    with open(LEAVE_FILE, "w") as f:
        json.dump(leave_requests, f, indent=4)


# -----------------------------
# INITIAL LOAD
# -----------------------------
employees = {}
leave_requests = []
leave_id_counter = 1

load_data()

# -----------------------------
# EMPLOYEE TOOLS
# -----------------------------
@mcp.tool()
def get_all_employees():
    return [{"emp_id": k, **v} for k, v in employees.items()]


@mcp.tool()
def get_employee_details(emp_id: int):
    emp_id = str(emp_id)
    return employees.get(emp_id, {"error": "Employee not found"})


@mcp.tool()
def add_employee(emp_id: int, name: str, department: str, leave_balance: int):
    emp_id = str(emp_id)

    if emp_id in employees:
        return "Employee already exists"

    employees[emp_id] = {
        "name": name,
        "department": department,
        "leave_balance": leave_balance
    }

    save_employees()
    return "Employee added"


@mcp.tool()
def delete_employee(emp_id: int):
    emp_id = str(emp_id)

    if emp_id not in employees:
        return "Employee not found"

    del employees[emp_id]
    save_employees()
    return "Employee deleted"


@mcp.tool()
def update_leave_balance(emp_id: int, new_balance: int):
    emp_id = str(emp_id)

    if emp_id not in employees:
        return "Employee not found"

    employees[emp_id]["leave_balance"] = new_balance
    save_employees()
    return "Balance updated"


@mcp.tool()
def search_employee(name: str):
    return [
        {"emp_id": k, **v}
        for k, v in employees.items()
        if name.lower() in v["name"].lower()
    ]


# -----------------------------
# LEAVE TOOLS
# -----------------------------
@mcp.tool()
def apply_leave(emp_id: int, days: int):
    global leave_id_counter
    emp_id = str(emp_id)

    if emp_id not in employees:
        return {"error": "Employee not found"}

    if employees[emp_id]["leave_balance"] < days:
        return {"error": "Insufficient balance"}

    request = {
        "leave_id": leave_id_counter,
        "emp_id": emp_id,
        "days": days,
        "status": "Pending",
        "applied_at": str(datetime.now())
    }

    leave_requests.append(request)
    leave_id_counter += 1

    save_leaves()
    return request


@mcp.tool()
def approve_leave(leave_id: int):
    for req in leave_requests:
        if req["leave_id"] == leave_id:
            emp_id = req["emp_id"]

            if employees[emp_id]["leave_balance"] < req["days"]:
                return "Insufficient balance"

            employees[emp_id]["leave_balance"] -= req["days"]
            req["status"] = "Approved"

            save_employees()
            save_leaves()

            return "Leave approved"

    return "Leave not found"


@mcp.tool()
def reject_leave(leave_id: int):
    for req in leave_requests:
        if req["leave_id"] == leave_id:
            req["status"] = "Rejected"
            save_leaves()
            return "Leave rejected"

    return "Leave not found"


@mcp.tool()
def cancel_leave(leave_id: int):
    for req in leave_requests:
        if req["leave_id"] == leave_id:
            req["status"] = "Cancelled"
            save_leaves()
            return "Leave cancelled"

    return "Leave not found"


@mcp.tool()
def get_leave_status(leave_id: int):
    for req in leave_requests:
        if req["leave_id"] == leave_id:
            return req
    return {"error": "Not found"}


@mcp.tool()
def view_all_leaves():
    return leave_requests


@mcp.tool()
def get_employee_leaves(emp_id: int):
    emp_id = str(emp_id)
    return [r for r in leave_requests if r["emp_id"] == emp_id]


# -----------------------------
# ANALYTICS
# -----------------------------
@mcp.tool()
def leave_summary():
    return {
        "total": len(leave_requests),
        "approved": sum(1 for r in leave_requests if r["status"] == "Approved"),
        "pending": sum(1 for r in leave_requests if r["status"] == "Pending"),
        "rejected": sum(1 for r in leave_requests if r["status"] == "Rejected")
    }


@mcp.tool()
def low_balance_employees(threshold: int = 3):
    return [
        {"emp_id": k, **v}
        for k, v in employees.items()
        if v["leave_balance"] <= threshold
    ]


# -----------------------------
# RESOURCE
# -----------------------------
@mcp.resource("employee://{emp_id}")
def employee_resource(emp_id: int):
    return get_employee_details(int(emp_id))


# -----------------------------
# PROMPT
# -----------------------------
@mcp.prompt()
def generate_leave_email(name: str, days: int):
    return f"Write a professional leave email for {name} requesting {days} days leave."


# -----------------------------
# RUN SERVER
# -----------------------------
if __name__ == "__main__":
    mcp.run(transport="stdio")