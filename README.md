# Construction Management for ERPNext v15

Production-ready construction project management app for ERPNext. Extends ERPNext without modifying core.

## Features

- **BOQ & Estimation**: Multi-level Bill of Quantities with WBS codes, detailed rate build-up, Material Request generation
- **Schedule & Tasks**: Uses ERPNext Task with Gantt charts, CPM analysis, task dependencies (FS/SS/FF/SF)
- **Progress Billing**: Client billing with cumulative tracking, retention, one-click Sales Invoice
- **Subcontractor Management**: Agreements, work measurement, billing, Purchase Invoice integration
- **Site Operations**: Daily reports, equipment logs with fuel tracking
- **Reports**: Schedule Progress, Critical Path, Project Cost, Material Reconciliation, RA Bill Register, Equipment Utilization, and more

<img width="1301" height="795" alt="Image" src="https://github.com/user-attachments/assets/1a4d1031-2e97-40af-a475-5880c89f364d" />

## Installation

```bash
cd ~/frappe-bench
bench get-app https://github.com/your-repo/construction.git
bench --site your-site.local install-app construction
bench --site your-site.local migrate
bench --site your-site.local clear-cache
```

## Quick Start

1. **Create BOQ**: Construction → Bill of Quantity → Save
2. **Add Items**: Actions → New BOQ Item (WBS code, description, qty, rate, rate build-up)
3. **Generate Schedule**: Project Schedule → Generate from BOQ
4. **View Gantt**: Task → Gantt
5. **Bill Progress**: Progress Bill → Make Sales Invoice

## Architecture

- 20 DocTypes for construction management
- Custom fields on ERPNext Task, Project, Stock Entry
- Upgrade-safe: No core modifications
- Uses ERPNext Task for scheduling with built-in Gantt charts

## License

MIT License - Copyright (c) 2025 Badeel Technology
