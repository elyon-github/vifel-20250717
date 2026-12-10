# -*- coding: utf-8 -*-
"""19.0.0.4.50: stock access rights back to what VIFEL had on 17.

VIFEL had tightened these standard stock rights on 17 and granted the real
ones through its own groups (Documentation Staff, Inventory Analyst, ...).
The 17->19 upgrade reloaded Odoo's defaults, so every inventory user could
delete transfers and pallets, the "Apply All" count wizard opened to them,
and any internal user could change pallet lines.

Each right below is set to its 17 value, except creating pallets: analysts
and documentation staff have been creating pallet numbers since go-live
(958 in the first 17 days), so that stays as it is on 19.

The records are then marked noupdate, so an update of the Stock module does
not bring the defaults back (same for "Set to quantity on hand", 4.49).
Only a right that is wider than listed is reduced; nothing is added. Old
values are kept as a CSV attachment. Running it again changes nothing.
"""
import base64
import logging

from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)

TAG = '19.0.0.4.50'
# xmlid in stock: (read, write, create, unlink) kept
RIGHTS = {
    'access_stock_picking_user': (1, 0, 0, 0),
    'access_stock_picking_manager': (1, 0, 0, 0),
    'access_stock_picking_type_manager': (1, 0, 0, 0),
    'access_stock_move_line_all': (1, 0, 0, 0),
    'access_stock_move_line_user': (1, 0, 0, 0),
    'access_stock_move_line_manager': (1, 0, 0, 0),
    'access_stock_location_manager': (1, 1, 0, 0),
    'access_stock_package_stock_user': (1, 1, 1, 0),
    'access_stock_package_stock_manager': (1, 1, 1, 1),
    # new on 19; on 17 only the inventory administrator had this wizard
    'access_stock_inventory_adjustment_name_user': (0, 0, 0, 0),
}
PERMS = ('perm_read', 'perm_write', 'perm_create', 'perm_unlink')


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {'lang': 'en_US'})
    backup = ['xmlid,id,' + ','.join(PERMS)]
    keep = ['action_view_set_quants_tree']
    for name, kept in RIGHTS.items():
        acl = env.ref('stock.%s' % name, raise_if_not_found=False)
        if not acl:
            _logger.warning("%s: stock.%s not found, skipped", TAG, name)
            continue
        keep.append(name)
        vals = {p: False for p, k in zip(PERMS, kept) if acl[p] and not k}
        if not vals:
            continue
        backup.append('stock.%s,%s,%s' % (
            name, acl.id, ','.join(str(int(acl[p])) for p in PERMS)))
        acl.write(vals)
        _logger.info("%s: %s (%s): removed %s", TAG, acl.name,
                     acl.group_id.name or 'everyone',
                     ', '.join(p[5:] for p in vals))
    if len(backup) > 1:
        env['ir.attachment'].create({
            'name': '%s access rights before.csv' % TAG,
            'datas': base64.b64encode('\n'.join(backup).encode('utf-8')),
            'mimetype': 'text/csv',
        })
    env['ir.model.data'].search([
        ('module', '=', 'stock'), ('name', 'in', keep), ('noupdate', '=', False),
    ]).write({'noupdate': True})
