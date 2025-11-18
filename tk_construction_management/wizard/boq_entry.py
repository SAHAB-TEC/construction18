# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
from odoo import api, fields, models, _


class BOQBudgetEntry(models.TransientModel):
    _name = 'boq.budget.entry'
    _description = "Change BOQ Budget Entry"

    subproject_id = fields.Many2one('tk.construction.project', string="Construction Project")
    type = fields.Selection([('insert', 'Insert BOQ Line'),
                             ('update', 'Update BOQ Line Qty'),
                             ('remove', 'Remove BOQ Line')], default='insert', string="Action Type")
    # Operation
    is_use_measure = fields.Boolean(related="subproject_id.is_use_measure")
    boq_budget_line_id = fields.Many2one('boq.budget', string="BOQ Line", domain="[('project_id','=',subproject_id)]")
    work_type_id = fields.Many2one('job.type', string="Work Type")
    work_subtype_ids = fields.Many2many(related="work_type_id.sub_category_ids", string="Sub Activities")
    work_subtype_id = fields.Many2one('job.sub.category', string="Work Sub Type",
                                      domain="[('id','in',work_subtype_ids)]")

    qty = fields.Float(string="Qty.", default=1.0)
    length = fields.Float(string="Length")
    width = fields.Float(string="Width")
    height = fields.Float(string="Height")
    total_qty = fields.Float(
        string="Total Qty.", compute="compute_total_qty", store=True)

    @api.depends('is_use_measure', 'length', 'width', 'height', 'qty')
    def compute_total_qty(self):
        for rec in self:
            if rec.is_use_measure:
                total_qty = rec.height * rec.width * rec.length * rec.qty
            else:
                total_qty = rec.qty
            rec.total_qty = total_qty

    @api.model
    def default_get(self, fields):
        res = super(BOQBudgetEntry, self).default_get(fields)
        res['subproject_id'] = self._context.get('active_id')
        return res

    @api.onchange('boq_budget_line_id', 'type')
    def onchange_type_boq_line(self):
        for rec in self:
            if rec.type in ['update', 'remove'] and rec.boq_budget_line_id:
                rec.work_type_id = rec.boq_budget_line_id.activity_id.id
                rec.work_subtype_id = rec.boq_budget_line_id.sub_activity_id.id
                rec.qty = rec.boq_budget_line_id.qty
                rec.length = rec.boq_budget_line_id.length
                rec.height = rec.boq_budget_line_id.height
                rec.width = rec.boq_budget_line_id.width
            else:
                rec.work_type_id = False
                rec.work_subtype_id = False
                rec.qty = False
                rec.length = False
                rec.height = False
                rec.width = False

    def action_update_boq_lines(self):
        if self.type == 'insert':
            boq_line_id = self.env['boq.budget'].create({
                'activity_id': self.work_type_id.id,
                'sub_activity_id': self.work_subtype_id.id,
                'qty': self.qty,
                'length': self.length,
                'height': self.height,
                'width': self.width,
                'project_id': self.subproject_id.id
            })
            new_budget_line_id = self.env['project.budget'].create({
                'sub_project_budget_id': self.subproject_id.budget_id.id,
                'job_type_id': self.work_type_id.id,
                'sub_category_id': self.work_subtype_id.id,
                'boq_qty': boq_line_id.total_qty,
                'boq_budget_line_id': boq_line_id.id
            })
            boq_line_id.budget_line_id = new_budget_line_id.id
        if self.type == 'update':
            if self.boq_budget_line_id.budget_line_id:
                self.boq_budget_line_id.budget_line_id.boq_qty = self.total_qty
                self.boq_budget_line_id.write({
                    'length': self.length,
                    'height': self.height,
                    'width': self.width,
                    'qty': self.qty,
                })
            else:
                record = self.env['project.budget'].sudo().search(
                    [('job_type_id', '=', self.work_type_id.id), ('sub_category_id', '=', self.work_subtype_id.id),
                     ('sub_project_budget_id', '=', self.subproject_id.budget_id.id)], limit=1)
                if record:
                    record.boq_qty = self.total_qty
                    self.boq_budget_line_id.write({
                        'length': self.length,
                        'height': self.height,
                        'width': self.width,
                        'qty': self.qty,
                        'budget_line_id': record.id
                    })
        if self.type == 'remove':
            if self.boq_budget_line_id.budget_line_id:
                self.boq_budget_line_id.budget_line_id.unlink()
                self.boq_budget_line_id.unlink()
            else:
                record = self.env['project.budget'].sudo().search(
                    [('job_type_id', '=', self.work_type_id.id), ('sub_category_id', '=', self.work_subtype_id.id),
                     ('sub_project_budget_id', '=', self.subproject_id.budget_id.id)], limit=1)
                if record:
                    record.unlink()
                    self.boq_budget_line_id.unlink()
