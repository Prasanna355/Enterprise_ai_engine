#!/usr/bin/env python3
"""
Generate 1000 rows of realistic enterprise request sample data.
"""

import csv
import random
from datetime import datetime, timedelta
import uuid

# Departments and their associated request templates
DEPARTMENT_REQUESTS = {
    "HR": [
        "I need to schedule interviews for the {role} position",
        "We need to hire a {role} for the {team} team",
        "Request for leave from {start_date} to {end_date}",
        "Need to process onboarding for new {role}",
        "Performance review required for {employee}",
        "Training request for {course} certification",
        "Need to update benefits enrollment for {employee}",
        "Employee {employee} needs relocation assistance",
        "Requesting sabbatical leave for {duration}",
        "Need to conduct exit interview for departing employee",
        "Salary review required for {role} position",
        "Team building event planning for {team} department",
        "Background check needed for new hire",
        "Need to process termination for {employee}",
        "Update job description for {role} opening",
        "Employee referral bonus claim for {employee}",
        "Remote work policy exception request",
        "Overtime approval needed for {team} team",
        "Emergency contact update for {employee}",
        "Medical leave documentation required",
    ],
    "Finance": [
        "Process invoice #{invoice_num} from vendor {vendor}",
        "Budget approval needed for Q{quarter} {department} expenses",
        "Expense report submission for {expense_type}",
        "Payment processing for vendor {vendor}",
        "Need financial audit for {department} department",
        "Tax documentation required for {year} filing",
        "Reimbursement request for {expense_type}",
        "Purchase order creation for {item}",
        "Budget reallocation from {from_dept} to {to_dept}",
        "Invoice dispute with vendor {vendor}",
        "Credit note processing for order #{order_num}",
        "Monthly financial report generation",
        "Capital expenditure approval for {item}",
        "Petty cash replenishment request",
        "Vendor payment verification needed",
        "Quarterly budget review for {department}",
        "Travel expense claim for {trip}",
        "Cost center creation for new project",
        "Payroll adjustment for {employee}",
        "Foreign currency payment processing",
    ],
    "Sales": [
        "New lead follow-up required for {company}",
        "Proposal needed for {company} deal",
        "Quote request for {product} - quantity {quantity}",
        "Contract renewal for {company}",
        "Demo scheduling with {company}",
        "Deal closing assistance for {company} opportunity",
        "Commission dispute for {deal_id}",
        "Territory reassignment request",
        "Pipeline review meeting setup",
        "Customer onboarding for {company}",
        "Competitor analysis for {market}",
        "Sales forecast update for Q{quarter}",
        "Discount approval for {company} deal",
        "Reference call setup with existing customer",
        "Trade show registration for {event}",
        "Customer complaint escalation from {company}",
        "Upsell opportunity identified at {company}",
        "Partner registration for {partner}",
        "RFP response preparation for {company}",
        "Lost deal analysis for {company}",
    ],
    "Development": [
        "Critical bug in {module} causing {issue}",
        "Feature request for {feature} in {product}",
        "Code review needed for PR #{pr_num}",
        "Deployment request for {environment} environment",
        "Technical debt cleanup in {module}",
        "Performance optimization needed for {component}",
        "Security patch required for {vulnerability}",
        "API integration with {service}",
        "Database migration needed for {table}",
        "Documentation update for {api}",
        "Load testing required for {feature}",
        "Hotfix deployment for production issue",
        "New microservice setup for {service}",
        "Refactoring needed in {module} module",
        "Mobile app crash on {device} device",
        "Login page not loading on {browser}",
        "Memory leak detected in {service}",
        "Infrastructure upgrade for {component}",
        "CI/CD pipeline fix needed",
        "Third-party library update required",
    ],
    "QA": [
        "Test case creation for {feature}",
        "Bug report: {bug_description}",
        "Automation script needed for {test_type}",
        "Regression testing for release {version}",
        "Performance testing for {feature}",
        "Security testing required for {module}",
        "Mobile testing on {device}",
        "API testing for {endpoint}",
        "Load testing for {component}",
        "Test environment setup needed",
        "Cross-browser testing for {feature}",
        "Accessibility testing required",
        "Integration testing for {modules}",
        "User acceptance testing coordination",
        "Test data preparation for {test_type}",
        "Bug triage meeting scheduling",
        "Quality metrics report generation",
        "Test coverage analysis for {module}",
        "Smoke testing for hotfix",
        "Exploratory testing for new feature",
    ],
    "Project Management": [
        "Project timeline update for {project}",
        "Resource allocation needed for {project}",
        "Sprint planning for {team} team",
        "Risk assessment for {project}",
        "Stakeholder meeting scheduling",
        "Project status report required",
        "Scope change request for {project}",
        "Milestone review for {project}",
        "Budget tracking for {project}",
        "Team capacity planning needed",
        "Vendor coordination for {project}",
        "Project kickoff meeting setup",
        "Retrospective scheduling for sprint {sprint_num}",
        "Project closure documentation",
        "Change management for {change}",
        "Dependency tracking update needed",
        "Resource conflict resolution",
        "Project escalation to management",
        "Timeline extension request",
        "Cross-team coordination meeting",
    ],
}

# Variables for template substitution
ROLES = ["Software Engineer", "Data Analyst", "Product Manager", "Designer", "DevOps Engineer",
         "QA Engineer", "Sales Representative", "Account Manager", "HR Specialist", "Finance Analyst"]
TEAMS = ["Engineering", "Product", "Sales", "Marketing", "Operations", "Support", "Research"]
EMPLOYEES = ["John Smith", "Jane Doe", "Mike Johnson", "Sarah Williams", "David Brown",
             "Emily Davis", "Robert Wilson", "Lisa Anderson", "James Taylor", "Jennifer Martinez"]
VENDORS = ["TechCorp", "CloudServices Inc", "DataPro Solutions", "SecureNet", "GlobalSupply",
           "InnovateTech", "DigiServices", "ProBusiness", "SmartSolutions", "NextGen Systems"]
COMPANIES = ["Acme Corp", "TechStart Inc", "Global Industries", "Innovation Labs", "FutureTech",
             "Digital Dynamics", "CloudFirst", "DataDriven Co", "SmartBiz", "NextLevel Enterprises"]
PRODUCTS = ["Enterprise Suite", "Analytics Platform", "Cloud Dashboard", "Mobile App", "API Gateway"]
MODULES = ["authentication", "payment", "user-profile", "dashboard", "reports", "notifications", "search"]
FEATURES = ["dark mode", "export functionality", "batch processing", "real-time sync", "multi-language support"]
ISSUES = ["page crashes", "data not loading", "slow performance", "incorrect calculations", "timeout errors"]
DEVICES = ["iPhone 15", "Samsung Galaxy S24", "iPad Pro", "Pixel 8", "MacBook Pro"]
BROWSERS = ["Chrome", "Firefox", "Safari", "Edge"]
ENVIRONMENTS = ["staging", "production", "development", "UAT"]
EXPENSE_TYPES = ["travel", "equipment", "software licenses", "training", "office supplies", "client entertainment"]
COURSES = ["AWS", "Azure", "PMP", "Scrum Master", "Python", "Kubernetes", "Security+"]
PROJECTS = ["Project Alpha", "Initiative Beta", "Platform Upgrade", "Migration 2024", "Digital Transformation"]

STAGES = ["submitted", "in_progress", "review", "approval", "completed"]
PRIORITIES = ["low", "medium", "high", "critical"]


def generate_random_date(start_days_ago=90, end_days_ago=0):
    """Generate a random date within the specified range"""
    start = datetime.now() - timedelta(days=start_days_ago)
    end = datetime.now() - timedelta(days=end_days_ago)
    delta = end - start
    random_days = random.randint(0, delta.days)
    return (start + timedelta(days=random_days)).strftime("%Y-%m-%d")


def fill_template(template):
    """Fill a template with random values"""
    return template.format(
        role=random.choice(ROLES),
        team=random.choice(TEAMS),
        employee=random.choice(EMPLOYEES),
        vendor=random.choice(VENDORS),
        company=random.choice(COMPANIES),
        product=random.choice(PRODUCTS),
        module=random.choice(MODULES),
        feature=random.choice(FEATURES),
        issue=random.choice(ISSUES),
        device=random.choice(DEVICES),
        browser=random.choice(BROWSERS),
        environment=random.choice(ENVIRONMENTS),
        expense_type=random.choice(EXPENSE_TYPES),
        course=random.choice(COURSES),
        project=random.choice(PROJECTS),
        start_date=generate_random_date(30, 10),
        end_date=generate_random_date(9, 0),
        duration="3 months",
        invoice_num=random.randint(10000, 99999),
        order_num=random.randint(10000, 99999),
        quarter=random.randint(1, 4),
        year=random.randint(2023, 2024),
        department=random.choice(list(DEPARTMENT_REQUESTS.keys())),
        from_dept=random.choice(list(DEPARTMENT_REQUESTS.keys())),
        to_dept=random.choice(list(DEPARTMENT_REQUESTS.keys())),
        item="office equipment",
        trip="client meeting in NYC",
        quantity=random.randint(10, 100),
        deal_id=f"DEAL-{random.randint(1000, 9999)}",
        market="cloud services",
        event="TechConf 2024",
        partner="Channel Partner XYZ",
        pr_num=random.randint(100, 999),
        service="payment gateway",
        vulnerability="CVE-2024-1234",
        api="REST API v2",
        table="user_sessions",
        component="backend service",
        version=f"{random.randint(1,5)}.{random.randint(0,9)}.{random.randint(0,9)}",
        bug_description=random.choice(ISSUES),
        test_type="regression",
        endpoint="/api/v1/users",
        modules="auth and payments",
        sprint_num=random.randint(1, 20),
        change="new workflow implementation",
    )


def introduce_noise(text, department):
    """Occasionally introduce noise to make data more realistic"""
    noise_actions = [
        lambda t, d: t,  # No change (60% of cases)
        lambda t, d: t,
        lambda t, d: t,
        lambda t, d: t,
        lambda t, d: t,
        lambda t, d: t,
        lambda t, d: t.lower(),  # Lowercase
        lambda t, d: t.upper(),  # Uppercase
        lambda t, d: t.replace(".", ""),  # Remove periods
        lambda t, d: "  " + t + "  ",  # Extra whitespace
        lambda t, d: t.replace(" ", "  "),  # Double spaces
    ]
    return random.choice(noise_actions)(text, department)


def introduce_department_noise(department):
    """Occasionally introduce typos or variations in department names"""
    noise_map = {
        "HR": ["HR", "hr", "H.R.", "Human Resources", "Hr", "H R", ""],
        "Finance": ["Finance", "finance", "Finace", "FINANCE", "Fin", "Financ", ""],
        "Sales": ["Sales", "sales", "SALES", "Sale", "Saless", ""],
        "Development": ["Development", "development", "Dev", "Developement", "DEVELOPMENT", ""],
        "QA": ["QA", "qa", "Q.A.", "Quality Assurance", "Qa", ""],
        "Project Management": ["Project Management", "PM", "project management", "Proj Mgmt", ""],
    }

    # 85% of the time, return correct value
    if random.random() < 0.85:
        return department

    return random.choice(noise_map.get(department, [department]))


def generate_recommended_action(department, text):
    """Generate a recommended action based on department and text"""
    actions = {
        "HR": ["Route to HR manager", "Schedule interview", "Process application", "Review request", "Assign to HR specialist"],
        "Finance": ["Route to accounts payable", "Send for approval", "Process payment", "Review budget", "Generate report"],
        "Sales": ["Assign to sales rep", "Schedule follow-up", "Create proposal", "Update CRM", "Notify account manager"],
        "Development": ["Create JIRA ticket", "Assign to dev team", "Schedule code review", "Deploy to staging", "Investigate issue"],
        "QA": ["Create test case", "Assign to QA lead", "Add to test queue", "Schedule testing", "Update test plan"],
        "Project Management": ["Update project plan", "Schedule meeting", "Assign resources", "Review timeline", "Send status update"],
    }
    return random.choice(actions.get(department, ["Route for review"]))


def generate_sample_data(num_rows=1000, output_file="data/sample_requests.csv"):
    """Generate sample data CSV"""

    # Ensure even distribution across departments
    departments = list(DEPARTMENT_REQUESTS.keys())
    rows_per_dept = num_rows // len(departments)

    data = []

    for dept in departments:
        for _ in range(rows_per_dept):
            template = random.choice(DEPARTMENT_REQUESTS[dept])
            request_text = fill_template(template)
            request_text = introduce_noise(request_text, dept)

            # Sometimes introduce department noise for Task 1 testing
            dept_value = introduce_department_noise(dept)

            row = {
                "request_id": str(uuid.uuid4()),
                "department": dept_value,
                "request_text": request_text,
                "current_stage": random.choice(STAGES),
                "priority": random.choice(PRIORITIES),
                "recommended_action": generate_recommended_action(dept, request_text),
                "created_date": generate_random_date(),
            }
            data.append(row)

    # Add remaining rows with random distribution
    remaining = num_rows - len(data)
    for _ in range(remaining):
        dept = random.choice(departments)
        template = random.choice(DEPARTMENT_REQUESTS[dept])
        request_text = fill_template(template)
        request_text = introduce_noise(request_text, dept)
        dept_value = introduce_department_noise(dept)

        row = {
            "request_id": str(uuid.uuid4()),
            "department": dept_value,
            "request_text": request_text,
            "current_stage": random.choice(STAGES),
            "priority": random.choice(PRIORITIES),
            "recommended_action": generate_recommended_action(dept, request_text),
            "created_date": generate_random_date(),
        }
        data.append(row)

    # Shuffle for randomness
    random.shuffle(data)

    # Write to CSV
    fieldnames = ["request_id", "department", "request_text", "current_stage", "priority", "recommended_action", "created_date"]

    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)

    # Print summary
    print(f"Generated {len(data)} rows")
    print(f"Output file: {output_file}")

    # Count by department
    dept_counts = {}
    missing_dept = 0
    for row in data:
        d = row["department"]
        if d == "":
            missing_dept += 1
        else:
            dept_counts[d] = dept_counts.get(d, 0) + 1

    print("\nDepartment distribution:")
    for dept, count in sorted(dept_counts.items()):
        print(f"  {dept}: {count}")
    print(f"  (missing/empty): {missing_dept}")

    # Count by priority
    print("\nPriority distribution:")
    priority_counts = {}
    for row in data:
        p = row["priority"]
        priority_counts[p] = priority_counts.get(p, 0) + 1
    for priority, count in sorted(priority_counts.items()):
        print(f"  {priority}: {count}")


if __name__ == "__main__":
    import os

    # Ensure output directory exists
    output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
    os.makedirs(output_dir, exist_ok=True)

    output_file = os.path.join(output_dir, "sample_requests.csv")
    generate_sample_data(1000, output_file)
