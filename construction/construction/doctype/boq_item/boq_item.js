// Copyright (c) 2025, Badeel Technology and contributors
// For license information, please see license.txt

frappe.ui.form.on('BOQ Item', {
	refresh: function(frm) {
		// Add link to parent BOQ
		if (frm.doc.bill_of_quantity && !frm.is_new()) {
			frm.add_custom_button(__('View Bill of Quantity'), function() {
				frappe.set_route('Form', 'Bill of Quantity', frm.doc.bill_of_quantity);
			});
		}

		// Add "Calculate Rate from Build Up" button
		if (frm.doc.rate_build_up && frm.doc.rate_build_up.length > 0) {
			frm.add_custom_button(__('Calculate Rate from Build Up'), function() {
				let total_cost = 0;
				frm.doc.rate_build_up.forEach(function(row) {
					row.cost = flt(row.qty) * flt(row.rate);
					total_cost += row.cost;
				});
				frm.set_value('rate', total_cost);
				frm.refresh_field('rate_build_up');
				frappe.show_alert({
					message: __('Rate calculated from build up: {0}', [format_currency(total_cost)]),
					indicator: 'green'
				});
			}, __('Actions'));
		}
	},

	bill_of_quantity: function(frm) {
		// Auto-fill project and cost_center from BOQ
		if (frm.doc.bill_of_quantity && !frm.doc.project) {
			frappe.db.get_value('Bill of Quantity', frm.doc.bill_of_quantity, ['project', 'cost_center'])
				.then(r => {
					if (r.message) {
						frm.set_value('project', r.message.project);
						frm.set_value('cost_center', r.message.cost_center);
					}
				});
		}
	},

	qty: function(frm) {
		frm.trigger('calculate_amount');
	},

	rate: function(frm) {
		frm.trigger('calculate_amount');
	},

	calculate_amount: function(frm) {
		let amount = flt(frm.doc.qty) * flt(frm.doc.rate);
		frm.set_value('amount', amount);
	}
});

// Rate Build Up child table events
frappe.ui.form.on('Rate Build Up', {
	qty: function(frm, cdt, cdn) {
		calculate_rate_build_up_cost(frm, cdt, cdn);
	},

	rate: function(frm, cdt, cdn) {
		calculate_rate_build_up_cost(frm, cdt, cdn);
	},

	rate_build_up_add: function(frm, cdt, cdn) {
		// Auto-set resource type from parent cost_head if first row
		let row = locals[cdt][cdn];
		if (frm.doc.rate_build_up && frm.doc.rate_build_up.length === 1 && frm.doc.cost_head) {
			const cost_head_mapping = {
				'Material': 'Material',
				'Labour': 'Labour',
				'Equipment': 'Equipment',
				'Subcontract': 'Subcontract'
			};
			if (cost_head_mapping[frm.doc.cost_head]) {
				frappe.model.set_value(cdt, cdn, 'resource_type', cost_head_mapping[frm.doc.cost_head]);
			}
		}
	}
});

function calculate_rate_build_up_cost(frm, cdt, cdn) {
	let row = locals[cdt][cdn];
	let cost = flt(row.qty) * flt(row.rate);
	frappe.model.set_value(cdt, cdn, 'cost', cost);
}
