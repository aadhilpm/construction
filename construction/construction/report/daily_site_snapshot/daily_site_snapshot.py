# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Daily Site Snapshot Report.

Compares yesterday vs today for manpower, machinery, and materials.
"""

from typing import Dict, List, Tuple

import frappe
from frappe import _
from frappe.utils import today, add_days


def execute(filters: Dict = None) -> Tuple[List[Dict], List[Dict]]:
	"""Execute Daily Site Snapshot report."""
	columns = get_columns()
	data = get_data(filters)

	return columns, data


def get_columns() -> List[Dict]:
	"""Get report columns."""
	return [
		{"label": _("Project"), "fieldname": "project", "fieldtype": "Link", "options": "Project", "width": 150},
		{"label": _("Date"), "fieldname": "date", "fieldtype": "Date", "width": 100},
		{"label": _("Manpower (Hours)"), "fieldname": "manpower_hours", "fieldtype": "Float", "width": 130},
		{"label": _("Machinery (Hours)"), "fieldname": "machinery_hours", "fieldtype": "Float", "width": 130},
		{"label": _("Materials Used"), "fieldname": "materials_count", "fieldtype": "Int", "width": 120},
		{"label": _("Weather"), "fieldname": "weather", "fieldtype": "Data", "width": 100}
	]


def get_data(filters: Dict) -> List[Dict]:
	"""Get report data."""
	data = []

	# Get date filter or default to today and yesterday
	target_date = filters.get("date") if filters and filters.get("date") else today()
	previous_date = add_days(target_date, -1)

	# Get project filter
	project_filters = {}
	if filters and filters.get("project"):
		project_filters["name"] = filters.get("project")

	projects = frappe.get_all("Project", filters=project_filters, pluck="name")

	for project in projects:
		for date in [previous_date, target_date]:
			# Get daily site report for this date
			report = frappe.db.get_value(
				"Daily Site Report",
				{"project": project, "date": date},
				["name", "weather"],
				as_dict=True
			)

			if not report:
				continue

			# Get manpower hours
			manpower = frappe.db.sql(
				"""
				SELECT SUM(hours) as total_hours
				FROM `tabDaily Site Report Manpower`
				WHERE parent = %(report)s
				""",
				{"report": report.name},
				as_dict=True
			)

			# Get machinery hours
			machinery = frappe.db.sql(
				"""
				SELECT SUM(run_hours) as total_hours
				FROM `tabDaily Site Report Machinery`
				WHERE parent = %(report)s
				""",
				{"report": report.name},
				as_dict=True
			)

			# Get materials count
			materials = frappe.db.sql(
				"""
				SELECT COUNT(*) as count
				FROM `tabDaily Site Report Material`
				WHERE parent = %(report)s
				""",
				{"report": report.name},
				as_dict=True
			)

			data.append({
				"project": project,
				"date": date,
				"manpower_hours": manpower[0].total_hours if manpower and manpower[0].total_hours else 0.0,
				"machinery_hours": machinery[0].total_hours if machinery and machinery[0].total_hours else 0.0,
				"materials_count": materials[0].count if materials else 0,
				"weather": report.weather
			})

	return data
