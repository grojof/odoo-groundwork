from lxml import etree

from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools.safe_eval import safe_eval


@tagged("post_install", "-at_install")
class TestHiddenEquipmentButton(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        owner = cls.env["res.partner"].create({"name": "Hidden owner"})
        cls.location = cls.env["fsm.location"].create(
            {"name": "Hidden location", "owner_id": owner.id}
        )
        cls.equipment, other = cls.env["fsm.equipment"].create(
            [
                {"name": name, "location_id": cls.location.id}
                for name in ("Hidden equipment", "Hidden other")
            ]
        )
        cls.tickets = cls.env["helpdesk.ticket"].create(
            [cls._ticket(cls.equipment), cls._ticket(cls.equipment)]
        )
        cls.env["helpdesk.ticket"].create(cls._ticket(other))
        field_service = "fieldservice.group_fsm_user,fieldservice.group_fsm_equipment"
        cls.technician = new_test_user(cls.env, "hidden-tech", groups=field_service)
        cls.agent = new_test_user(
            cls.env,
            "hidden-agent",
            groups=f"{field_service},helpdesk_mgmt.group_helpdesk_user",
        )

    @classmethod
    def _ticket(cls, equipment):
        return {
            "name": "Hidden",
            "description": "Hidden",
            "equipment_id": equipment.id,
            "fsm_location_id": cls.location.id,
        }

    def _form(self, user):
        """The equipment as the web client opens it: its view, then its fields."""
        equipment = self.equipment.with_user(user)
        view = self.env.ref("fieldservice.fsm_equipment_form_view")
        arch = etree.fromstring(equipment.get_view(view.id, "form")["arch"])
        names = {
            node.get("name")
            for node in arch.iter("field")
            if not any(parent.tag == "field" for parent in node.iterancestors())
        }
        equipment.web_read({name: {} for name in names})
        return arch.xpath("//button[.//field[@name='helpdesk_ticket_count']]")

    def test_technician_opens_equipment_without_button(self):
        self.assertFalse(self._form(self.technician))

    def test_button_opens_tickets_of_equipment(self):
        buttons = self._form(self.agent)
        self.assertEqual(len(buttons), 1)
        equipment = self.equipment.with_user(self.agent)
        self.assertEqual(equipment.helpdesk_ticket_count, 2)
        self.assertEqual(buttons[0].get("type"), "object")
        action = getattr(equipment, buttons[0].get("name"))()
        self.assertEqual(action["res_model"], "helpdesk.ticket")
        domain, context = action["domain"], action["context"]
        domain = safe_eval(domain) if isinstance(domain, str) else domain
        context = safe_eval(context) if isinstance(context, str) else context
        tickets = self.env["helpdesk.ticket"].with_user(self.agent)
        self.assertEqual(tickets.search(domain), self.tickets)
        ticket = tickets.with_context(**context).create(
            {"name": "New", "description": "New"}
        )
        self.assertEqual(ticket.equipment_id, self.equipment)
        self.assertEqual(ticket.fsm_location_id, self.location)
