# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Project Schedule DocType Controller.

Manages project schedules using ERPNext Task documents.
Integrates with BOQ items for cost-schedule integration and provides CPM analysis.
"""

from typing import Dict, List

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import date_diff, flt, getdate, add_days, today


class ProjectSchedule(Document):
	"""Project Schedule controller.

	Features:
	- Uses ERPNext Task DocType for schedule tasks
	- Task scheduling with BOQ integration
	- Critical path calculation (CPM)
	- Progress tracking
	- Schedule variance analysis
	- Built-in Gantt chart support via Task
	"""

	def validate(self) -> None:
		"""Validate Project Schedule before save/submit."""
		self.validate_dates()
		self.calculate_duration()
		self.calculate_task_summaries()
		self.calculate_progress()
		self.validate_task_dates()
		self.update_status()

	def on_submit(self) -> None:
		"""Update status on submit and lock linked tasks."""
		self.status = "Active"
		self.db_set("status", "Active", update_modified=False)

		# Mark all linked tasks as baseline locked
		frappe.db.sql("""
			UPDATE `tabTask`
			SET custom_baseline_locked = 1
			WHERE custom_project_schedule = %s
		""", self.name)

	def on_cancel(self) -> None:
		"""Update status on cancel and unlock tasks."""
		self.status = "Cancelled"
		self.db_set("status", "Cancelled", update_modified=False)

		# Unlock tasks
		frappe.db.sql("""
			UPDATE `tabTask`
			SET custom_baseline_locked = 0
			WHERE custom_project_schedule = %s
		""", self.name)

	def on_trash(self) -> None:
		"""Handle deletion of schedule."""
		# Unlink all tasks (don't delete them, just unlink)
		frappe.db.sql("""
			UPDATE `tabTask`
			SET custom_project_schedule = NULL
			WHERE custom_project_schedule = %s
		""", self.name)

	def validate_dates(self) -> None:
		"""Validate schedule dates."""
		if self.schedule_start_date and self.schedule_end_date:
			if getdate(self.schedule_start_date) > getdate(self.schedule_end_date):
				frappe.throw(_("Schedule Start Date cannot be after Schedule End Date"))

	def calculate_duration(self) -> None:
		"""Calculate total schedule duration."""
		if self.schedule_start_date and self.schedule_end_date:
			self.total_duration_days = date_diff(self.schedule_end_date, self.schedule_start_date) + 1

	def get_tasks(self) -> List[Dict]:
		"""Get all tasks linked to this schedule.

		Returns:
			List of Task documents as dicts
		"""
		return frappe.get_all(
			"Task",
			filters={"custom_project_schedule": self.name},
			fields=["name", "subject", "status", "exp_start_date", "exp_end_date",
					"act_start_date", "act_end_date", "progress", "custom_task_id",
					"custom_boq_item", "custom_planned_cost", "custom_actual_cost"],
			order_by="custom_task_id asc"
		)

	def calculate_task_summaries(self) -> None:
		"""Calculate task count summaries from linked Task documents."""
		tasks = self.get_tasks()

		if not tasks:
			self.total_tasks = 0
			self.completed_tasks = 0
			self.in_progress_tasks = 0
			return

		self.total_tasks = len(tasks)
		self.completed_tasks = sum(1 for task in tasks if task.status == "Completed")
		self.in_progress_tasks = sum(1 for task in tasks if task.status == "Working")

	def calculate_progress(self) -> None:
		"""Calculate overall progress percentage.

		Uses weighted average based on task durations.
		"""
		tasks = frappe.db.sql("""
			SELECT
				DATEDIFF(exp_end_date, exp_start_date) + 1 as duration,
				progress
			FROM `tabTask`
			WHERE custom_project_schedule = %s
		""", self.name, as_dict=True)

		if not tasks:
			self.overall_progress_percent = 0
			return

		total_weighted_progress = 0
		total_weight = 0

		for task in tasks:
			weight = flt(task.duration) if task.duration else 1
			progress = flt(task.progress)

			total_weighted_progress += weight * progress
			total_weight += weight

		if total_weight > 0:
			self.overall_progress_percent = total_weighted_progress / total_weight
		else:
			self.overall_progress_percent = 0

	def validate_task_dates(self) -> None:
		"""Validate task dates are within schedule dates."""
		tasks = self.get_tasks()

		if not tasks:
			return

		for task in tasks:
			if task.exp_start_date and self.schedule_start_date:
				if getdate(task.exp_start_date) < getdate(self.schedule_start_date):
					frappe.msgprint(
						_("Task {0}: Start date is before schedule start date").format(task.subject),
						indicator="orange"
					)

			if task.exp_end_date and self.schedule_end_date:
				if getdate(task.exp_end_date) > getdate(self.schedule_end_date):
					frappe.msgprint(
						_("Task {0}: End date is after schedule end date").format(task.subject),
						indicator="orange"
					)

	def update_status(self) -> None:
		"""Update schedule status based on completion."""
		if self.docstatus == 1:
			if self.completed_tasks == self.total_tasks and self.total_tasks > 0:
				self.status = "Completed"
			elif self.in_progress_tasks > 0:
				self.status = "Active"

	def calculate_critical_path(self) -> Dict:
		"""Calculate critical path using CPM (Critical Path Method).

		Returns:
			Dict with critical path tasks and duration
		"""
		from construction.construction.utils.schedule_utils import calculate_critical_path_cpm

		return calculate_critical_path_cpm(self.name)


@frappe.whitelist()
def generate_schedule_from_boq(boq: str, project: str, start_date: str) -> dict:
	"""Generate Project Schedule from BOQ items by creating Task documents.

	Args:
		boq: Name of the Bill of Quantity
		project: Name of the Project
		start_date: Schedule start date

	Returns:
		Project Schedule document dict
	"""
	boq_doc = frappe.get_doc("Bill of Quantity", boq)

	if boq_doc.docstatus != 1:
		frappe.throw(_("BOQ must be submitted to generate schedule"))

	# Create schedule
	schedule = frappe.new_doc("Project Schedule")
	schedule.project = project
	schedule.boq = boq
	schedule.schedule_start_date = start_date
	schedule.status = "Draft"

	# Save to get a name
	schedule.insert()

	# Default duration estimation (can be customized)
	duration_by_cost_head = {
		"Material": 5,
		"Labour": 10,
		"Equipment": 7,
		"Subcontract": 15,
		"Overheads": 3
	}

	current_date = getdate(start_date)
	created_tasks = []

	# Get BOQ items from database
	boq_items = frappe.get_all(
		"BOQ Item",
		filters={"bill_of_quantity": boq},
		fields=["name", "description", "cost_head", "amount"],
		order_by="wbs_code"
	)

	# Generate Task documents from BOQ items
	for idx, item in enumerate(boq_items, start=1):
		# Estimate duration based on cost head
		duration = duration_by_cost_head.get(item.get("cost_head"), 7)

		# Calculate end date
		task_end_date = add_days(current_date, duration - 1)

		# Create Task document
		task = frappe.get_doc({
			"doctype": "Task",
			"subject": item.get("description", "")[:140] if item.get("description") else f"Task {idx}",
			"project": project,
			"exp_start_date": current_date,
			"exp_end_date": task_end_date,
			"status": "Open",
			"priority": "Medium",
			"progress": 0,
			# Custom fields
			"custom_project_schedule": schedule.name,
			"custom_task_id": f"T{idx:03d}",
			"custom_boq_item": item.get("name"),
			"custom_planned_cost": item.get("amount")
		})
		task.insert()
		created_tasks.append(task.name)

		# Move to next task (sequential by default)
		current_date = add_days(task_end_date, 1)

	# Update schedule end date
	if created_tasks:
		last_task = frappe.get_doc("Task", created_tasks[-1])
		schedule.schedule_end_date = last_task.exp_end_date
		schedule.save()

	frappe.msgprint(_("Created {0} tasks from BOQ").format(len(created_tasks)), alert=True)

	return schedule.as_dict()


@frappe.whitelist()
def update_task_progress(schedule: str, task_id: str, progress_percent: float, remarks: str = None) -> None:
	"""Update progress for a specific task.

	Args:
		schedule: Name of the Project Schedule
		task_id: Task ID (custom_task_id field)
		progress_percent: Progress percentage (0-100)
		remarks: Optional remarks
	"""
	# Find the task by custom_task_id
	task_name = frappe.db.get_value(
		"Task",
		{"custom_project_schedule": schedule, "custom_task_id": task_id},
		"name"
	)

	if not task_name:
		frappe.throw(_("Task {0} not found in schedule").format(task_id))

	task = frappe.get_doc("Task", task_name)

	# Update progress
	old_progress = task.progress or 0
	task.progress = flt(progress_percent)

	# Update status and actual dates based on progress
	if progress_percent == 0:
		task.status = "Open"
	elif progress_percent == 100:
		task.status = "Completed"
		if not task.act_end_date:
			task.act_end_date = today()
	else:
		task.status = "Working"
		if not task.act_start_date:
			task.act_start_date = today()

	# Calculate schedule variance
	if task.act_end_date and task.exp_end_date:
		variance = date_diff(task.exp_end_date, task.act_end_date)
		task.custom_schedule_variance_days = variance

	# Save task
	task.save()

	# Log progress update
	frappe.get_doc({
		"doctype": "Task Progress Log",
		"project_schedule": schedule,
		"task": task_name,
		"task_id": task_id,
		"task_name": task.subject,
		"date": today(),
		"previous_progress": old_progress,
		"current_progress": progress_percent,
		"progress_change": progress_percent - old_progress,
		"remarks": remarks
	}).insert()

	frappe.msgprint(_("Task {0} progress updated to {1}%").format(task_id, progress_percent))
