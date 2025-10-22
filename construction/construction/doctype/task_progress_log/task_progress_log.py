# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Task Progress Log DocType Controller.

Tracks progress updates for schedule tasks.
"""

import frappe
from frappe.model.document import Document


class TaskProgressLog(Document):
	"""Task Progress Log controller.

	Records daily/weekly progress updates for tasks.
	"""

	def validate(self) -> None:
		"""Set default values."""
		if not self.updated_by:
			self.updated_by = frappe.session.user
