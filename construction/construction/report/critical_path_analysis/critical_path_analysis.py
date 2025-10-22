# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Critical Path Analysis Report.

Shows critical path tasks and float analysis.
"""

from typing import Dict, List, Tuple

import frappe
from frappe import _

from construction.construction.utils.schedule_utils import calculate_critical_path_cpm


def execute(filters: Dict = None) -> Tuple[List[Dict], List[Dict], str]:
	"""Execute Critical Path Analysis report."""
	columns = get_columns()
	data = get_data(filters)

	# Message summary
	message = None
	if filters and filters.get("schedule"):
		cp_data = calculate_critical_path_cpm(filters.get("schedule"))
		message = f"Critical Path Duration: <b>{cp_data['duration']} days</b><br>"
		message += f"Critical Tasks: <b>{len(cp_data['critical_path'])}</b>"

	return columns, data, message


def get_columns() -> List[Dict]:
	"""Get report columns."""
	return [
		{"label": _("Task ID"), "fieldname": "task_id", "fieldtype": "Data", "width": 80},
		{"label": _("Task Name"), "fieldname": "task_name", "fieldtype": "Data", "width": 200},
		{"label": _("Duration"), "fieldname": "duration", "fieldtype": "Int", "width": 80},
		{"label": _("Early Start"), "fieldname": "es", "fieldtype": "Int", "width": 90},
		{"label": _("Early Finish"), "fieldname": "ef", "fieldtype": "Int", "width": 90},
		{"label": _("Late Start"), "fieldname": "ls", "fieldtype": "Int", "width": 90},
		{"label": _("Late Finish"), "fieldname": "lf", "fieldtype": "Int", "width": 90},
		{"label": _("Total Float"), "fieldname": "float_days", "fieldtype": "Int", "width": 90},
		{"label": _("Critical?"), "fieldname": "is_critical", "fieldtype": "Data", "width": 80}
	]


def get_data(filters: Dict) -> List[Dict]:
	"""Get report data."""
	data = []

	if not filters or not filters.get("schedule"):
		return data

	# Calculate critical path
	cp_result = calculate_critical_path_cpm(filters.get("schedule"))

	# Get critical task IDs
	critical_task_ids = {task["task_id"] for task in cp_result["critical_path"]}

	# Add critical path tasks
	for task in cp_result["critical_path"]:
		data.append({
			"task_id": task["task_id"],
			"task_name": task["task_name"],
			"duration": task["duration"],
			"es": 0,  # Calculated in CPM
			"ef": 0,
			"ls": 0,
			"lf": 0,
			"float_days": 0,
			"is_critical": "Yes"
		})

	# Add tasks with float
	for task in cp_result["tasks_with_float"]:
		data.append({
			"task_id": task["task_id"],
			"task_name": task["task_name"],
			"duration": 0,  # Not in return data
			"es": task["es"],
			"ef": task["ef"],
			"ls": task["ls"],
			"lf": task["lf"],
			"float_days": task["float_days"],
			"is_critical": "No"
		})

	return data
