import json
from ortools.sat.python import cp_model

# Instance: FG-6DA8751879
INSTANCE_TOKEN = "FG-6DA8751879"

machines = ["M1", "M2", "M3", "M4", "M5", "M6"]
jobs = [
    "J1",
    "J2",
    "J3",
    "J4",
    "J5",
    "J6",
    "J7",
    "J8",
    "J9",
    "J10",
    "J11",
    "J12",
    "J13",
    "J14",
    "J15",
    "J16",
    "J17",
    "J18",
]

# Reconciled running costs from Brief
cost = {
    "J1": {"M1": 7, "M2": 13, "M3": 1, "M4": 10, "M5": 13, "M6": 11},
    "J2": {"M1": 10, "M2": 12, "M3": 10, "M4": 1, "M5": 8, "M6": 9},
    "J3": {"M1": 12, "M2": 9, "M3": 2, "M4": 13, "M5": 10, "M6": 13},
    "J4": {"M1": 1, "M2": 9, "M3": 10, "M4": 7, "M5": 8, "M6": 9},
    "J5": {"M1": 2, "M2": 10, "M3": 11, "M4": 11, "M5": 1, "M6": 9},
    "J6": {"M1": 8, "M2": 1, "M3": 9, "M4": 8, "M5": 10, "M6": 12},
    "J7": {"M1": 10, "M2": 9, "M3": 8, "M4": 12, "M5": 1, "M6": 12},
    "J8": {"M1": 10, "M2": 7, "M3": 8, "M4": 2, "M5": 10, "M6": 13},
    "J9": {"M1": 8, "M2": 12, "M3": 12, "M4": 11, "M5": 8, "M6": 3},
    "J10": {"M1": 12, "M2": 3, "M3": 9, "M4": 9, "M5": 11, "M6": 11},
    "J11": {"M1": 11, "M2": 1, "M3": 8, "M4": 9, "M5": 8, "M6": 9},
    "J12": {"M1": 7, "M2": 13, "M3": 12, "M4": 13, "M5": 10, "M6": 3},
    "J13": {"M1": 9, "M2": 7, "M3": 10, "M4": 3, "M5": 11, "M6": 13},
    "J14": {"M1": 7, "M2": 8, "M3": 3, "M4": 13, "M5": 12, "M6": 9},
    "J15": {"M1": 7, "M2": 9, "M3": 9, "M4": 13, "M5": 1, "M6": 10},
    "J16": {"M1": 7, "M2": 11, "M3": 8, "M4": 8, "M5": 1, "M6": 11},
    "J17": {"M1": 2, "M2": 12, "M3": 10, "M4": 7, "M5": 11, "M6": 9},
    "J18": {"M1": 11, "M2": 9, "M3": 9, "M4": 7, "M5": 1, "M6": 12},
}

# Reconciled eligibility (Section B + Section G exemption: J16 includes M5)
eligibility = {
    "J1": ["M3", "M6"],
    "J2": ["M2", "M3", "M4"],
    "J3": ["M1", "M2", "M3", "M6"],
    "J4": ["M1", "M4", "M5"],
    "J5": ["M1", "M5"],
    "J6": ["M1", "M2", "M5", "M6"],
    "J7": ["M1", "M2", "M5", "M6"],
    "J8": ["M2", "M4", "M6"],
    "J9": ["M5", "M6"],
    "J10": ["M2", "M3"],
    "J11": ["M1", "M2"],
    "J12": ["M1", "M4", "M6"],
    "J13": ["M4", "M6"],
    "J14": ["M1", "M2", "M3", "M4"],
    "J15": ["M1", "M2", "M5"],
    "J16": ["M2", "M5", "M6"],
    "J17": ["M1", "M4", "M6"],
    "J18": ["M2", "M3", "M5"],
}

# Section C: Separations (cannot share a line)
conflicts = [
    ("J16", "J17"),
    ("J5", "J8"),
    ("J11", "J18"),
    ("J10", "J3"),
    ("J18", "J9"),
]

# Section D: Tier precedence (first job strictly lower tier number than second)
precedence = [("J5", "J11"), ("J5", "J9"), ("J17", "J13"), ("J11", "J3")]

model = cp_model.CpModel()

# Decision variables: x[(j, m)] = 1 if job j is assigned to machine m
x = {}
for j in jobs:
  for m in machines:
    x[(j, m)] = model.NewBoolVar(f"{j}_{m}")

# 1. Every job assigned to EXACTLY ONE machine
for j in jobs:
  model.Add(sum(x[(j, m)] for m in machines) == 1)

# 2. Section A: Line capacity (no line > 4 jobs)
for m in machines:
  model.Add(sum(x[(j, m)] for j in jobs) <= 4)

# 3. Section B & G: Clearances / Eligibility
for j in jobs:
  for m in machines:
    if m not in eligibility[j]:
      model.Add(x[(j, m)] == 0)

# 4. Section C: Separations
for j1, j2 in conflicts:
  for m in machines:
    model.Add(x[(j1, m)] + x[(j2, m)] <= 1)

# 5. Section D: Tier precedence (M1=1, M2=2, ..., M6=6)
tier = {"M1": 1, "M2": 2, "M3": 3, "M4": 4, "M5": 5, "M6": 6}
for j_high, j_low in precedence:
  tier_high = sum(tier[m] * x[(j_high, m)] for m in machines)
  tier_low = sum(tier[m] * x[(j_low, m)] for m in machines)
  model.Add(tier_high < tier_low)

# 6. Section E2: Audit staffing (HARD RULE: M1 must run EXACTLY 3 jobs)
model.Add(sum(x[(j, "M1")] for j in jobs) == 3)

# Objective: Minimize total running cost (Target <= 32)
total_cost = sum(cost[j][m] * x[(j, m)] for j in jobs for m in machines)
model.Minimize(total_cost)

solver = cp_model.CpSolver()
status = solver.Solve(model)

if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
  assignment = {}
  for j in jobs:
    for m in machines:
      if solver.Value(x[(j, m)]) == 1:
        assignment[j] = m

  output = {
      "assignment": assignment,
      "objective": int(solver.ObjectiveValue()),
      "model_url": "REPLACE_WITH_YOUR_RAW_GITHUB_URL",
  }
  print(json.dumps(output, indent=2))
else:
  print("No feasible solution found!")
