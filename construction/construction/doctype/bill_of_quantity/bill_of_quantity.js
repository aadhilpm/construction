// Copyright (c) 2025, Badeel Technology and contributors
// For license information, please see license.txt

frappe.ui.form.on('Bill of Quantity', {
	refresh: function(frm) {
		// Add custom buttons
		if (!frm.is_new()) {
			// Add "New BOQ Item" button
			frm.add_custom_button(__('New BOQ Item'), function() {
				frappe.new_doc('BOQ Item', {
					bill_of_quantity: frm.doc.name,
					project: frm.doc.project,
					cost_center: frm.doc.cost_center
				});
			}, __('Actions'));

			// Add "Refresh BOQ Items" button
			frm.add_custom_button(__('Refresh Items'), function() {
				frm.trigger('load_boq_items');
			}, __('Actions'));

			// Add "Make Material Request" button for submitted BOQs
			if (frm.doc.docstatus === 1) {
				frm.add_custom_button(__('Material Request'), function() {
					frappe.call({
						method: 'construction.construction.doctype.bill_of_quantity.bill_of_quantity.make_material_request_from_boq',
						args: {
							boq: frm.doc.name,
							only_shortfall: 1
						},
						callback: function(r) {
							if (r.message) {
								frappe.model.sync(r.message);
								frappe.set_route('Form', 'Material Request', r.message.name);
							}
						}
					});
				}, __('Create'));
			}

			// Load BOQ Items into HTML field
			frm.trigger('load_boq_items');
		}
	},

	load_boq_items: function(frm) {
		if (frm.is_new()) {
			return;
		}

		frappe.call({
			method: 'frappe.client.get_list',
			args: {
				doctype: 'BOQ Item',
				filters: {
					bill_of_quantity: frm.doc.name
				},
				fields: ['name', 'wbs_code', 'description', 'cost_head', 'qty', 'uom', 'rate', 'amount', 'status'],
				order_by: 'wbs_code asc',
				limit_page_length: 0
			},
			callback: function(r) {
				if (r.message) {
					frm.trigger('render_boq_items', r.message);
				}
			}
		});
	},

	render_boq_items: function(frm, items) {
		const wrapper = frm.fields_dict.boq_items_html.$wrapper;
		wrapper.empty();

		if (!items || items.length === 0) {
			wrapper.html(`
				<div class="text-muted" style="padding: 20px; text-align: center;">
					<p>No BOQ Items found.</p>
					<p>Click <strong>Actions → New BOQ Item</strong> to add items to this BOQ.</p>
				</div>
			`);
			return;
		}

		// Build table HTML
		let html = `
			<div class="boq-items-container" style="padding: 10px 0;">
				<div style="margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center;">
					<strong>${items.length} Items</strong>
					<span class="text-muted">Total: ${format_currency(frm.doc.total_estimated_cost, frm.doc.currency)}</span>
				</div>
				<table class="table table-bordered table-hover" style="margin: 0;">
					<thead>
						<tr style="background-color: #f5f7fa;">
							<th style="width: 10%;">WBS Code</th>
							<th style="width: 30%;">Description</th>
							<th style="width: 12%;">Cost Head</th>
							<th style="width: 10%;">Quantity</th>
							<th style="width: 8%;">UOM</th>
							<th style="width: 12%;">Rate</th>
							<th style="width: 12%;">Amount</th>
							<th style="width: 6%;">Status</th>
						</tr>
					</thead>
					<tbody>
		`;

		items.forEach(item => {
			const description_short = item.description ?
				(item.description.length > 100 ? item.description.substring(0, 100) + '...' : item.description) :
				'';

			const status_color = {
				'Draft': 'orange',
				'Active': 'green',
				'Completed': 'blue',
				'Cancelled': 'red'
			}[item.status] || 'gray';

			html += `
				<tr style="cursor: pointer;" onclick="frappe.set_route('Form', 'BOQ Item', '${item.name}');">
					<td><strong>${item.wbs_code || ''}</strong></td>
					<td>${description_short}</td>
					<td><span class="badge badge-secondary">${item.cost_head || ''}</span></td>
					<td class="text-right">${format_number(item.qty, null, 3)}</td>
					<td>${item.uom || ''}</td>
					<td class="text-right">${format_currency(item.rate, frm.doc.currency)}</td>
					<td class="text-right"><strong>${format_currency(item.amount, frm.doc.currency)}</strong></td>
					<td><span class="indicator-pill ${status_color}">${item.status || 'Draft'}</span></td>
				</tr>
			`;
		});

		html += `
					</tbody>
				</table>
			</div>
		`;

		wrapper.html(html);
	},

	onload: function(frm) {
		// Set filters for BOQ Item links
		frm.set_query('bill_of_quantity', 'BOQ Item', function() {
			return {
				filters: {
					name: frm.doc.name
				}
			};
		});
	}
});
