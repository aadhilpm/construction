# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Measurement Sheet DocType Controller.

Child table for work measurement in subcontractor agreements and bills.
"""

from frappe.model.document import Document
from frappe.utils import flt


class MeasurementSheet(Document):
	"""Measurement Sheet controller.

	Tracks measured quantities for subcontractor work.
	"""

	def validate(self) -> None:
		"""Calculate amount from qty and rate."""
		self.amount = flt(self.qty_measured) * flt(self.rate)
