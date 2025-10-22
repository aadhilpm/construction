# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Schedule utility functions.

Critical path calculation, schedule analysis, and task management utilities.
Works with ERPNext Task DocType for schedule management.
"""

from typing import Dict, List

import frappe
from frappe.utils import flt, date_diff


def calculate_critical_path_cpm(schedule_name: str) -> Dict:
	"""Calculate critical path using Critical Path Method (CPM).

	Works with ERPNext Task documents linked to Project Schedule.

	Args:
		schedule_name: Name of the Project Schedule

	Returns:
		Dict with critical_path tasks, duration, and float times
	"""
	# Get all tasks linked to this schedule
	tasks = frappe.db.sql("""
		SELECT
			name,
			custom_task_id as task_id,
			subject as task_name,
			DATEDIFF(exp_end_date, exp_start_date) + 1 as duration
		FROM `tabTask`
		WHERE custom_project_schedule = %s
		ORDER BY custom_task_id
	""", schedule_name, as_dict=True)

	if not tasks:
		return {
			"critical_path": [],
			"duration": 0,
			"tasks_with_float": []
		}

	# Build task dictionary with dependencies
	tasks_dict = {}
	for task in tasks:
		# Get dependencies for this task
		dependencies = frappe.db.sql("""
			SELECT
				t2.custom_task_id as task_id,
				td.custom_dependency_type as dependency_type,
				td.custom_lag_days as lag_days
			FROM `tabTask Depends On` td
			INNER JOIN `tabTask` t2 ON t2.name = td.task
			WHERE td.parent = %s
		""", task.name, as_dict=True)

		tasks_dict[task.task_id] = {
			"task_id": task.task_id,
			"task_name": task.task_name,
			"duration": task.duration or 0,
			"predecessors": [],
			"successors": [],
			"es": 0,  # Early Start
			"ef": 0,  # Early Finish
			"ls": 0,  # Late Start
			"lf": 0,  # Late Finish
			"float": 0  # Total Float
		}

		# Add dependencies
		for dep in dependencies:
			tasks_dict[task.task_id]["predecessors"].append({
				"task_id": dep.task_id,
				"type": dep.dependency_type or "Finish-to-Start (FS)",
				"lag": dep.lag_days or 0
			})

	# Build successor relationships
	for task_id, task_data in tasks_dict.items():
		for pred in task_data["predecessors"]:
			pred_id = pred["task_id"]
			if pred_id in tasks_dict:
				tasks_dict[pred_id]["successors"].append(task_id)

	# Forward pass - Calculate Early Start/Finish
	for task_id in topological_sort(tasks_dict):
		task = tasks_dict[task_id]

		if not task["predecessors"]:
			# Start task - ES = 0
			task["es"] = 0
		else:
			# ES = max(predecessor EF + lag)
			max_es = 0
			for pred in task["predecessors"]:
				pred_task = tasks_dict.get(pred["task_id"])
				if pred_task:
					# Handle different dependency types
					dep_type = pred["type"]

					if "Finish-to-Start" in dep_type:
						pred_time = pred_task["ef"]
					elif "Start-to-Start" in dep_type:
						pred_time = pred_task["es"]
					elif "Finish-to-Finish" in dep_type:
						pred_time = pred_task["ef"] - task["duration"]
					else:  # Start-to-Finish
						pred_time = pred_task["es"] - task["duration"]

					pred_time += pred["lag"]
					max_es = max(max_es, pred_time)
			task["es"] = max_es

		task["ef"] = task["es"] + task["duration"]

	# Project duration
	project_duration = max(task["ef"] for task in tasks_dict.values()) if tasks_dict else 0

	# Backward pass - Calculate Late Start/Finish
	for task_id in reversed(topological_sort(tasks_dict)):
		task = tasks_dict[task_id]

		if not task["successors"]:
			# End task - LF = project duration
			task["lf"] = project_duration
		else:
			# LF = min(successor LS - lag)
			min_lf = project_duration
			for succ_id in task["successors"]:
				succ_task = tasks_dict[succ_id]
				min_lf = min(min_lf, succ_task["ls"])
			task["lf"] = min_lf

		task["ls"] = task["lf"] - task["duration"]
		task["float"] = task["lf"] - task["ef"]

	# Identify critical path (tasks with zero float)
	critical_path = [
		{"task_id": tid, "task_name": t["task_name"], "duration": t["duration"]}
		for tid, t in tasks_dict.items()
		if t["float"] == 0
	]

	# Tasks with float
	tasks_with_float = [
		{
			"task_id": tid,
			"task_name": t["task_name"],
			"float_days": t["float"],
			"es": t["es"],
			"ef": t["ef"],
			"ls": t["ls"],
			"lf": t["lf"]
		}
		for tid, t in tasks_dict.items()
		if t["float"] > 0
	]

	return {
		"critical_path": critical_path,
		"duration": project_duration,
		"tasks_with_float": tasks_with_float
	}


def topological_sort(tasks_dict: Dict) -> List[str]:
	"""Perform topological sort on tasks based on dependencies.

	Args:
		tasks_dict: Dictionary of tasks with predecessor/successor relationships

	Returns:
		List of task IDs in topological order
	"""
	# Calculate in-degree for each task
	in_degree = {task_id: len(task["predecessors"]) for task_id, task in tasks_dict.items()}

	# Queue of tasks with no predecessors
	queue = [task_id for task_id, degree in in_degree.items() if degree == 0]

	sorted_tasks = []

	while queue:
		current = queue.pop(0)
		sorted_tasks.append(current)

		# Reduce in-degree for successors
		for succ_id in tasks_dict[current]["successors"]:
			in_degree[succ_id] -= 1
			if in_degree[succ_id] == 0:
				queue.append(succ_id)

	# Check for cycles
	if len(sorted_tasks) != len(tasks_dict):
		frappe.msgprint("Warning: Circular dependency detected in schedule", indicator="red")

	return sorted_tasks


def calculate_schedule_variance(schedule_name: str) -> Dict:
	"""Calculate schedule variance (SV) and schedule performance index (SPI).

	Args:
		schedule_name: Name of the Project Schedule

	Returns:
		Dict with SV and SPI metrics
	"""
	tasks = frappe.db.sql("""
		SELECT
			DATEDIFF(exp_end_date, exp_start_date) + 1 as duration,
			progress
		FROM `tabTask`
		WHERE custom_project_schedule = %s
	""", schedule_name, as_dict=True)

	if not tasks:
		return {"sv_days": 0, "spi": 0, "interpretation": "No tasks"}

	planned_value = 0
	earned_value = 0

	for task in tasks:
		# Planned Value = duration
		task_pv = flt(task.duration)

		# Earned Value = PV * progress%
		task_ev = task_pv * flt(task.progress) / 100

		planned_value += task_pv
		earned_value += task_ev

	# Schedule Variance (in duration units)
	sv = earned_value - planned_value

	# Schedule Performance Index
	spi = earned_value / planned_value if planned_value > 0 else 0

	return {
		"sv_days": sv,
		"spi": spi,
		"interpretation": "Ahead of schedule" if sv > 0 else "Behind schedule" if sv < 0 else "On schedule"
	}


def get_task_by_boq_item(boq_item: str) -> List[Dict]:
	"""Get all ERPNext Tasks linked to a BOQ item.

	Args:
		boq_item: Name of the BOQ Item

	Returns:
		List of tasks with schedule info
	"""
	tasks = frappe.db.sql("""
		SELECT
			t.custom_task_id as task_id,
			t.subject as task_name,
			t.status,
			t.progress as progress_percent,
			t.exp_start_date as start_date,
			t.exp_end_date as end_date,
			t.custom_project_schedule as schedule_name,
			t.project
		FROM
			`tabTask` t
		INNER JOIN
			`tabProject Schedule` ps ON ps.name = t.custom_project_schedule
		WHERE
			t.custom_boq_item = %(boq_item)s
			AND ps.docstatus = 1
		ORDER BY
			t.exp_start_date
	""", {"boq_item": boq_item}, as_dict=True)

	return tasks


def get_resource_utilization(schedule_name: str, resource_type: str = None) -> Dict:
	"""Get resource utilization summary for a schedule.

	Args:
		schedule_name: Name of the Project Schedule
		resource_type: Optional filter (Manpower/Equipment/Material)

	Returns:
		Dict with resource utilization data
	"""
	# Query resources from tasks linked to this schedule
	filters = {"parent": ["in", frappe.db.sql_list("""
		SELECT name FROM `tabTask`
		WHERE custom_project_schedule = %s
	""", schedule_name)]}

	if resource_type:
		filters["resource_type"] = resource_type

	resources = frappe.get_all(
		"Resource Allocation",
		filters=filters,
		fields=["resource_type", "resource", "allocation_percent", "planned_hours", "actual_hours"]
	)

	resource_summary = {}

	for resource in resources:
		key = f"{resource.resource_type}_{resource.resource}"

		if key not in resource_summary:
			resource_summary[key] = {
				"resource_type": resource.resource_type,
				"resource_name": resource.resource,
				"total_planned_hours": 0,
				"total_actual_hours": 0
			}

		resource_summary[key]["total_planned_hours"] += flt(resource.planned_hours)
		resource_summary[key]["total_actual_hours"] += flt(resource.actual_hours)

	return {
		"resources": list(resource_summary.values()),
		"total_count": len(resource_summary)
	}
