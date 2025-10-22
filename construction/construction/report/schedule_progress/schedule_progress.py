# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Schedule Progress Report.

Shows task-level progress with status and variance tracking.
Uses ERPNext Task documents for scheduling.
"""

from typing import Dict, List, Tuple

import frappe
from frappe import _
from frappe.utils import flt, date_diff, getdate


def execute(filters: Dict = None) -> Tuple[List[Dict], List[Dict]]:
	"""Execute Schedule Progress report."""
	columns = get_columns()
	data = get_data(filters)

	return columns, data


def get_columns() -> List[Dict]:
	"""Get report columns."""
	return [
		{"label": _("Schedule"), "fieldname": "schedule", "fieldtype": "Link", "options": "Project Schedule", "width": 150},
		{"label": _("Project"), "fieldname": "project", "fieldtype": "Link", "options": "Project", "width": 150},
		{"label": _("Task"), "fieldname": "task", "fieldtype": "Link", "options": "Task", "width": 150},
		{"label": _("Task ID"), "fieldname": "task_id", "fieldtype": "Data", "width": 80},
		{"label": _("Task Name"), "fieldname": "task_name", "fieldtype": "Data", "width": 200},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
		{"label": _("Start Date (Planned)"), "fieldname": "start_date", "fieldtype": "Date", "width": 120},
		{"label": _("End Date (Planned)"), "fieldname": "end_date", "fieldtype": "Date", "width": 120},
		{"label": _("Start Date (Actual)"), "fieldname": "actual_start_date", "fieldtype": "Date", "width": 120},
		{"label": _("End Date (Actual)"), "fieldname": "actual_end_date", "fieldtype": "Date", "width": 120},
		{"label": _("Duration (Days)"), "fieldname": "duration_days", "fieldtype": "Int", "width": 100},
		{"label": _("Progress %"), "fieldname": "progress_percent", "fieldtype": "Percent", "width": 100},
		{"label": _("Variance (Days)"), "fieldname": "variance_days", "fieldtype": "Int", "width": 100},
		{"label": _("Planned Cost"), "fieldname": "planned_cost", "fieldtype": "Currency", "width": 120},
		{"label": _("Actual Cost"), "fieldname": "actual_cost", "fieldtype": "Currency", "width": 120},
		{"label": _("BOQ Item"), "fieldname": "boq_item", "fieldtype": "Link", "options": "BOQ Item", "width": 120}
	]


def get_data(filters: Dict) -> List[Dict]:
	"""Get report data from ERPNext Task documents."""
	data = []

	# Build filters for Project Schedule
	schedule_filters = {"docstatus": 1}
	if filters:
		if filters.get("project"):
			schedule_filters["project"] = filters.get("project")
		if filters.get("schedule"):
			schedule_filters["name"] = filters.get("schedule")

	# Get schedules
	schedules = frappe.get_all(
		"Project Schedule",
		filters=schedule_filters,
		fields=["name", "project"]
	)

	for schedule in schedules:
		# Get tasks linked to this schedule
		tasks = frappe.db.sql("""
			SELECT
				name,
				custom_task_id as task_id,
				subject as task_name,
				status,
				exp_start_date as start_date,
				exp_end_date as end_date,
				act_start_date as actual_start_date,
				act_end_date as actual_end_date,
				DATEDIFF(exp_end_date, exp_start_date) + 1 as duration_days,
				progress as progress_percent,
				custom_planned_cost as planned_cost,
				custom_actual_cost as actual_cost,
				custom_schedule_variance_days as variance_days,
				custom_boq_item as boq_item
			FROM
				`tabTask`
			WHERE
				custom_project_schedule = %(schedule)s
			ORDER BY
				custom_task_id
		""", {"schedule": schedule.name}, as_dict=True)

		for task in tasks:
			data.append({
				"schedule": schedule.name,
				"project": schedule.project,
				"task": task.name,
				"task_id": task.task_id,
				"task_name": task.task_name,
				"status": task.status,
				"start_date": task.start_date,
				"end_date": task.end_date,
				"actual_start_date": task.actual_start_date,
				"actual_end_date": task.actual_end_date,
				"duration_days": task.duration_days,
				"progress_percent": task.progress_percent,
				"variance_days": task.variance_days,
				"planned_cost": task.planned_cost,
				"actual_cost": task.actual_cost,
				"boq_item": task.boq_item
			})

	return data
