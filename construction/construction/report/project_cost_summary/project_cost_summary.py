# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Project Cost Summary Report.

Shows budget vs actual costs by cost head for projects.
"""

from typing import Dict, List, Tuple

import frappe
from frappe import _
from frappe.utils import flt

from construction.construction.utils.cost_utils import calculate_cost_variance


def execute(filters: Dict = None) -> Tuple[List[Dict], List[Dict]]:
	"""Execute Project Cost Summary report.

	Args:
		filters: Report filters (project, from_date, to_date)

	Returns:
		Tuple of (columns, data)
	"""
	columns = get_columns()
	data = get_data(filters)

	return columns, data


def get_columns() -> List[Dict]:
	"""Get report columns.

	Returns:
		List of column definitions
	"""
	return [
		{
			"label": _("Project"),
			"fieldname": "project",
			"fieldtype": "Link",
			"options": "Project",
			"width": 200
		},
		{
			"label": _("Cost Head"),
			"fieldname": "cost_head",
			"fieldtype": "Data",
			"width": 150
		},
		{
			"label": _("Budget"),
			"fieldname": "budget",
			"fieldtype": "Currency",
			"width": 120
		},
		{
			"label": _("Actual"),
			"fieldname": "actual",
			"fieldtype": "Currency",
			"width": 120
		},
		{
			"label": _("Variance"),
			"fieldname": "variance",
			"fieldtype": "Currency",
			"width": 120
		},
		{
			"label": _("Variance %"),
			"fieldname": "variance_percent",
			"fieldtype": "Percent",
			"width": 100
		}
	]


def get_data(filters: Dict) -> List[Dict]:
	"""Get report data.

	Args:
		filters: Report filters

	Returns:
		List of data rows
	"""
	data = []

	# Get projects based on filter
	project_filters = {}
	if filters and filters.get("project"):
		project_filters["name"] = filters.get("project")

	projects = frappe.get_all("Project", filters=project_filters, pluck="name")

	for project in projects:
		# Get cost variance for project
		variance_data = calculate_cost_variance(project)

		# Add rows for each cost head
		for cost_head in ["Material", "Labour", "Equipment", "Subcontract", "Overheads", "Total"]:
			if cost_head in variance_data:
				row = variance_data[cost_head]
				data.append({
					"project": project if cost_head == "Material" else "",  # Show project only in first row
					"cost_head": cost_head,
					"budget": row["budget"],
					"actual": row["actual"],
					"variance": row["variance"],
					"variance_percent": row["variance_percent"]
				})

	return data
