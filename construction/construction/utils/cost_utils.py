# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Cost analysis utility functions.

Helper functions for project cost tracking and variance analysis.
"""

from typing import Dict, Optional

import frappe
from frappe.utils import flt


def get_boq_budget_by_project(project: str) -> Dict[str, float]:
	"""Get BOQ budget breakdown by cost head for a project.

	Args:
		project: Name of the Project

	Returns:
		Dict mapping cost_head to budget amount
	"""
	# Get submitted BOQs for project
	boqs = frappe.get_all(
		"Bill of Quantity",
		filters={"project": project, "docstatus": 1},
		pluck="name"
	)

	if not boqs:
		return {}

	# Get latest BOQ (by creation date)
	latest_boq = frappe.db.get_value(
		"Bill of Quantity",
		{"name": ["in", boqs]},
		["name"],
		order_by="creation desc"
	)

	if not latest_boq:
		return {}

	# Get budget by cost head from BOQ items
	items = frappe.db.sql(
		"""
		SELECT
			cost_head,
			SUM(amount) as budget
		FROM
			`tabBOQ Item`
		WHERE
			bill_of_quantity = %(boq)s
		GROUP BY
			cost_head
		""",
		{"boq": latest_boq},
		as_dict=True
	)

	budget = {item.cost_head: flt(item.budget) for item in items}
	budget["Total"] = sum(budget.values())

	return budget


def get_actual_costs_by_project(project: str, cost_center: Optional[str] = None) -> Dict[str, float]:
	"""Get actual costs from GL Entries for a project.

	Args:
		project: Name of the Project
		cost_center: Optional cost center filter

	Returns:
		Dict with actual cost breakdown
	"""
	filters = {
		"project": project,
		"is_cancelled": 0
	}

	if cost_center:
		filters["cost_center"] = cost_center

	# Get total debits from GL Entry
	total = frappe.db.sql(
		"""
		SELECT
			SUM(debit) - SUM(credit) as total_cost
		FROM
			`tabGL Entry`
		WHERE
			project = %(project)s
			AND is_cancelled = 0
			{cost_center_clause}
		""".format(
			cost_center_clause="AND cost_center = %(cost_center)s" if cost_center else ""
		),
		{"project": project, "cost_center": cost_center},
		as_dict=True
	)

	actual_cost = flt(total[0].total_cost) if total and total[0].total_cost else 0.0

	# TODO: Break down by Material/Labour/Equipment based on account types
	# This requires mapping accounts to cost heads in settings

	return {
		"Total": actual_cost,
		"Material": 0.0,  # Placeholder
		"Labour": 0.0,  # Placeholder
		"Equipment": 0.0,  # Placeholder
		"Subcontract": 0.0,  # Placeholder
		"Overheads": 0.0  # Placeholder
	}


def calculate_cost_variance(project: str) -> Dict[str, Dict[str, float]]:
	"""Calculate cost variance for a project.

	Args:
		project: Name of the Project

	Returns:
		Dict with budget, actual, variance for each cost head
	"""
	budget = get_boq_budget_by_project(project)
	actuals = get_actual_costs_by_project(project)

	variance = {}

	for cost_head in ["Material", "Labour", "Equipment", "Subcontract", "Overheads", "Total"]:
		budget_amt = budget.get(cost_head, 0.0)
		actual_amt = actuals.get(cost_head, 0.0)
		var_amt = budget_amt - actual_amt
		var_pct = (var_amt / budget_amt * 100) if budget_amt else 0.0

		variance[cost_head] = {
			"budget": budget_amt,
			"actual": actual_amt,
			"variance": var_amt,
			"variance_percent": var_pct
		}

	return variance
